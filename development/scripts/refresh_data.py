"""Monthly, staged evidence refresh. No automatic outreach, expansion or scheduler installation."""
import argparse
from contextlib import contextmanager, closing, redirect_stdout
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
import plistlib
import sys
from pathlib import Path
import shutil
import sqlite3
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile

try:
    from .build_coverage_inventory import build_inventory
    from .build_database import build_database
    from .prepare_rag_pilot import chunks
    from .rag_pilot import index_embeddings, passages, document_text, content_key
    from .openai_client import load_environment, normalise
    from .execution_budget import RunBudget, budget_scope
    from .evidence_paths import evidence_directory
    from .application_store import ApplicationStore
    from .contacts import ContactBook
except ImportError:
    from build_coverage_inventory import build_inventory
    from build_database import build_database
    from prepare_rag_pilot import chunks
    from rag_pilot import index_embeddings, passages, document_text, content_key
    from openai_client import load_environment, normalise
    from execution_budget import RunBudget, budget_scope
    from evidence_paths import evidence_directory
    from application_store import ApplicationStore
    from contacts import ContactBook

ROOT = Path(__file__).resolve().parent.parent
ROR_LATEST = 'https://zenodo.org/api/records?q=conceptrecid%3A6347574&all_versions=true&sort=mostrecent&size=1'
NAMES = {'cordis-h2020.zip':'cordis-h2020.zip', 'cordis-fp7.zip':'cordis-fp7.zip',
         'cordis-horizon.zip':'cordis-horizon.zip'}


def timestamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def file_hash(path, algorithm='sha256'):
    h = hashlib.new(algorithm)
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name('.'+path.name+'.'+uuid.uuid4().hex)
    try:
        with temporary.open('w') as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def exclusive_refresh(runtime):
    runtime = Path(runtime); runtime.mkdir(parents=True, exist_ok=True)
    with (runtime / '.refresh.lock').open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another refresh is running. No changes made.') from None
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def due(last_success, at=None):
    if not last_success:
        return True
    return (at or dt.datetime.now(dt.timezone.utc)) - dt.datetime.fromisoformat(last_success) >= dt.timedelta(days=30)


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Upstream URL redirected; inspect the official endpoint before changing configuration.')


class HTTP:
    def request(self, url, headers=None):
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme!='https' or parsed.hostname not in ('cordis.europa.eu','zenodo.org') or parsed.username or parsed.port not in (None,443):
            raise ValueError('Unexpected bulk-source endpoint.')
        req = urllib.request.Request(url, headers={'User-Agent':'ResearchBridgeEU-CoursePrototype/1.0', **(headers or {})})
        return urllib.request.build_opener(NoRedirects).open(req, timeout=45)

    def json(self, url):
        with self.request(url) as response:
            raw = response.read(2_000_001)
            if len(raw)>2_000_000: raise ValueError('Release metadata exceeds limit.')
            return json.loads(raw)

    def download(self, url, target, headers):
        try:
            with self.request(url,headers) as response, Path(target).open('wb') as stream:
                count = 0
                for block in iter(lambda: response.read(1024*1024), b''):
                    count += len(block)
                    if count>150_000_000: raise ValueError('Archive exceeds compressed-size limit.')
                    stream.write(block)
                return {'status':200,'etag':response.headers.get('ETag'),
                        'last_modified':response.headers.get('Last-Modified')}
        except urllib.error.HTTPError as error:
            if error.code==304: return {'status':304}
            raise


def validate_zip(path):
    with zipfile.ZipFile(path) as archive:
        if len(archive.infolist())>1000 or sum(i.file_size for i in archive.infolist())>2_000_000_000:
            raise ValueError('Archive expansion exceeds limits.')
        if archive.testzip() is not None:
            raise ValueError('Archive CRC validation failed.')
    # Archive contents are read by name, never extracted to arbitrary filesystem paths.


def baseline(data, runtime):
    manifest = json.loads((Path(data)/'sources.json').read_text())
    result = []
    for archive in manifest['archives']:
        name = Path(archive['path']).name
        key = NAMES.get(name, 'ror.zip' if name.startswith('ror-') else None)
        if key is None: continue
        result.append({'key':key,'url':archive['download_url'],'sha256':archive['sha256'],
            'local_path':os.path.relpath((Path(data)/archive['path']).resolve(),Path(runtime).resolve()),
            'release':archive['source_page'].split('doi.org/')[-1] if key=='ror.zip' else None})
    if {r['key'] for r in result} != set(NAMES)|{'ror.zip'}:
        raise ValueError('Expected three CORDIS archives and one ROR archive.')
    return result


def acquire(previous, stage, runtime, http, offline=False):
    """Verify retained archives before conditional reuse; publisher MD5 authenticates ROR download integrity."""
    sources = [dict(source) for source in previous]
    if not offline:
        records = http.json(ROR_LATEST)['hits']['hits']
        if not records: raise ValueError('No ROR release returned.')
        latest = records[0]
        if str(latest['conceptrecid'])!='6347574': raise ValueError('Unexpected ROR concept record.')
        files = [f for f in latest['files'] if f['key'].endswith('.zip') and f['key'].startswith('v2.')]
        if len(files)!=1: raise ValueError('Expected one ROR v2 archive.')
        ror = next(r for r in sources if r['key']=='ror.zip')
        file = files[0]
        if not file['checksum'].startswith('md5:'): raise ValueError('Unrecognised ROR checksum algorithm.')
        ror.update(url=file['links']['self'], release=latest['doi'], expected_md5=file['checksum'][4:])
    results = []
    for source in sources:
        old = next(p for p in previous if p['key']==source['key'])
        retained = Path(runtime)/old['local_path']
        if not retained.is_file() or file_hash(retained)!=old['sha256']:
            raise ValueError('Retained archive missing or changed: '+source['key'])
        target = stage/'raw'/source['key']; target.parent.mkdir(parents=True, exist_ok=True)
        reuse = offline or (source['key']=='ror.zip' and file_hash(retained,'md5')==source['expected_md5'])
        headers = {}
        if source['url']==old['url']:
            if old.get('etag'): headers['If-None-Match']=old['etag']
            if old.get('last_modified'): headers['If-Modified-Since']=old['last_modified']
        response = {'status':'retained_offline' if offline else 'publisher_checksum_match'}
        if not reuse:
            response = http.download(source['url'],target,headers)
            if response['status']==304:
                if source['url']!=old['url'] or not headers: raise ValueError('Unexpected conditional response.')
                reuse = True
            elif response['status']!=200: raise ValueError('Unexpected download status.')
        if reuse: shutil.copy2(retained,target)
        validate_zip(target)
        if source.get('expected_md5') and file_hash(target,'md5')!=source['expected_md5']:
            raise ValueError('ROR publisher checksum mismatch.')
        source.update(sha256=file_hash(target), md5=file_hash(target,'md5'), bytes=target.stat().st_size,
                      etag=response.get('etag',old.get('etag')), last_modified=response.get('last_modified',old.get('last_modified')),
                      acquisition=response['status'])
        results.append(source)
    return results


def copy_database(source, target):
    with closing(sqlite3.connect(Path(source).resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(target)) as dest:
        src.backup(dest)


def refresh_pilot(catalogue, previous_pilot, target, research_date):
    """Refresh existing members only; missing/empty members stop publication for manual review."""
    copy_database(previous_pilot,target)
    old,_,_ = passages(previous_pilot)
    selected = sorted({row['project_id'] for row in old})
    if not selected: raise ValueError('Cannot refresh an empty pilot.')
    rows = []
    with closing(sqlite3.connect(Path(catalogue).resolve().as_uri()+'?mode=ro',uri=True)) as source:
        source.row_factory=sqlite3.Row
        for identifier in selected:
            p=source.execute('SELECT * FROM projects WHERE project_id=?',(identifier,)).fetchone()
            if p is None or not p['objective']:
                raise ValueError('Pilot member missing/empty; manual review required: '+identifier)
            participants=[dict(r) for r in source.execute("SELECT DISTINCT name,country,role,ended FROM participations WHERE project_id=? AND activity_type='HES' ORDER BY country,name",(identifier,))]
            for position,(left,right,text) in enumerate(chunks(p['objective'])):
                h=hashlib.sha256(text.encode()).hexdigest()
                rows.append((f'project:{identifier}:objective:{position}:{h[:12]}',identifier,p['title'],p['acronym'],text,
                    p['source_url'],p['updated_at'],p['start_date'],p['end_date'],json.dumps(participants,ensure_ascii=False),left,right,h))
    fingerprint=hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    with closing(sqlite3.connect(target)) as db, db:
        db.execute('DELETE FROM passages')
        db.executemany('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',rows)
        db.execute("INSERT INTO passage_search(passage_search) VALUES('rebuild')")
        db.executemany('INSERT OR REPLACE INTO metadata VALUES(?,?)', [('corpus_fingerprint',fingerprint),('as_of',research_date),('refreshed_at',timestamp()),('membership_policy','existing_members_only')])
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Pilot integrity check failed.')
    return {'projects':len(selected),'passages':len(rows),'corpus_fingerprint':fingerprint}


def count_guard(before, after):
    for table in ('institutions','projects','participations'):
        # Large additions/removals require investigation, not blind scheduling or an override switch.
        if before[table] and not .8 <= after[table]/before[table] <= 1.2:
            raise ValueError('Unexpected '+table+' count change; inspect sources before publication.')


def counts(path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        return {t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('institutions','projects','participations')}


def publish(runtime, stage, manifest, hook=None):
    snapshots=Path(runtime)/'evidence_snapshots'; snapshots.mkdir(exist_ok=True)
    identifier=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:8]
    destination=snapshots/identifier
    for source in manifest['archives']:
        source['local_path']=str(Path('evidence_snapshots')/identifier/'raw'/source['key'])
    manifest['snapshot_id']=identifier
    write_json(stage/'manifest.json',manifest)
    if hook: hook('before_publication')
    os.replace(stage,destination)
    temporary=Path(runtime)/('.evidence-pointer-'+uuid.uuid4().hex)
    try:
        temporary.symlink_to(Path('evidence_snapshots')/identifier,target_is_directory=True)
        os.replace(temporary,Path(runtime)/'evidence_current')
    finally:
        temporary.unlink(missing_ok=True)
    # The pointer is the publication commit. Its manifest remains authoritative after a crash.
    return destination


def refresh_catalogue(runtime, data, previous, http, offline=False, rebuild=False, hook=None, embedder=index_embeddings):
    active=evidence_directory(runtime)
    if not all((active/name).is_file() for name in ('researchbridge.db','rag_pilot.db','rag_embeddings.db')):
        raise ValueError('Initial evidence files missing; prepare the catalogue, pilot and embedding cache before refresh.')
    with tempfile.TemporaryDirectory(prefix='.refresh-stage-',dir=runtime) as temporary:
        stage=Path(temporary)/'snapshot'; stage.mkdir()
        archives=acquire(previous,stage,runtime,http,offline)
        changed=[a['key'] for a in archives if a['sha256']!=next(p['sha256'] for p in previous if p['key']==a['key'])]
        if not changed and not rebuild:
            for a in archives: a['local_path']=next(p['local_path'] for p in previous if p['key']==a['key'])
            return {'status':'unchanged','archives':archives,'changed_archives':[], 'published':False,'new_embeddings':0}
        ror=next(a for a in archives if a['key']=='ror.zip')
        inventory=build_inventory(stage/'raw',stage/'processed',ror_archive='ror.zip',ror_release=ror['release'],expected_md5=ror['md5'])
        catalogue=build_database(stage/'processed',stage/'researchbridge.db')
        count_guard(counts(active/'researchbridge.db'),catalogue['counts'])
        pilot=refresh_pilot(stage/'researchbridge.db',active/'rag_pilot.db',stage/'rag_pilot.db',dt.date.today().isoformat())
        copy_database(active/'rag_embeddings.db',stage/'rag_embeddings.db')
        settings=load_environment(); model=settings['embedding_model']
        rows,_,_=passages(stage/'rag_pilot.db')
        with closing(sqlite3.connect(stage/'rag_embeddings.db')) as db:
            missing=sum(not db.execute('SELECT 1 FROM embeddings WHERE model=? AND content_hash=?',(model,content_key(document_text(r)))).fetchone() for r in rows)
        if missing>1000: raise ValueError('More than 1000 new embeddings required; inspect corpus/model change before spending.')
        budget=RunBudget(max_models=0,max_tools=0,max_delegations=0,max_embeddings=math.ceil(missing/16),seconds=180)
        try:
            with budget_scope(budget), redirect_stdout(sys.stderr):
                embeddings=embedder(stage/'rag_pilot.db',stage/'rag_embeddings.db')
        except Exception as error:
            error.refresh_budget=budget.snapshot()
            raise
        # Verify every required vector exists, even when a caller injects an indexing implementation.
        with closing(sqlite3.connect(stage/'rag_embeddings.db')) as db:
            dimensions=set()
            for row in rows:
                found=db.execute('SELECT vector_json,dimensions FROM embeddings WHERE model=? AND content_hash=?',(model,content_key(document_text(row)))).fetchone()
                if not found or len(json.loads(found[0]))!=found[1]: raise ValueError('Staged embedding index is incomplete.')
                normalise(json.loads(found[0]))
                dimensions.add(found[1])
            if len(dimensions)!=1: raise ValueError('Staged embedding dimensions are inconsistent.')
        manifest={'created_at':timestamp(),'origin':'offline_replay' if offline else 'live',
            'archives':archives,'catalogue':catalogue['counts'],'pilot':pilot,'embeddings':embeddings,
            'budget':budget.snapshot(),'prior_snapshot':str(active), 'last_live_success':None if offline else timestamp()}
        destination=publish(runtime,stage,manifest,hook)
        return {'status':'published','archives':archives,'changed_archives':changed,'published':True,
            'snapshot_id':destination.name,'counts':catalogue['counts'],'pilot':pilot,'embeddings':embeddings,
            'new_embeddings':embeddings['new_embeddings'],'budget':budget.snapshot()}


def refresh_contacts(runtime, registry=None):
    book=ContactBook(ApplicationStore(Path(runtime)/'application.db'),registry) if registry else ContactBook(ApplicationStore(Path(runtime)/'application.db'))
    entities=sorted({s['entity_id'] for s in book.sources.values()})
    results=[book.discover(entity) for entity in entities]
    return {'status':'completed' if all(r['status']=='checked' for r in results) else 'partial', 'entities':results}


def run_refresh(runtime=ROOT/'runtime', data=ROOT/'data', force=False, offline=False, rebuild=False,
                include_contacts=True, http=None, hook=None, embedder=index_embeddings, contact_refresher=refresh_contacts):
    runtime,data=Path(runtime),Path(data)
    with exclusive_refresh(runtime):
        state_path=runtime/'refresh_state.json'
        state=json.loads(state_path.read_text()) if state_path.is_file() else {}
        active=evidence_directory(runtime)
        manifest=json.loads((active/'manifest.json').read_text()) if (active/'manifest.json').is_file() else None
        # Recover committed source provenance even if a crash prevented the audit-state write.
        prior=(state.get('archives') if state.get('active_snapshot')==active.name else None) or (manifest['archives'] if manifest else state.get('archives')) or baseline(data,runtime)
        previous_success=state.get('last_success')
        if not force and not offline and not due(previous_success) and (not include_contacts or state.get('contacts_included')):
            return {'status':'not_due','last_success':previous_success,'interval_days':30}
        attempt=timestamp(); report={'status':'running','started_at':attempt,'origin':'offline_replay' if offline else 'live'}
        write_json(state_path,dict(state,last_attempt=attempt,status='running'))
        try:
            catalogue=refresh_catalogue(runtime,data,prior,http or HTTP(),offline,rebuild,hook,embedder)
            report['catalogue']=catalogue
            if hook: hook('after_catalogue')
            if include_contacts and not offline:
                report['contacts']=contact_refresher(runtime)
            else: report['contacts']={'status':'skipped','reason':'Offline replay or explicitly disabled.'}
            report['status']='partial' if report['contacts']['status']=='partial' else 'completed'
            if not offline:
                state.update(archives=catalogue['archives'],last_catalogue_success=timestamp(),active_snapshot=evidence_directory(runtime).name,contacts_included=include_contacts)
                if report['status']=='completed':state['last_success']=timestamp()
            # Offline replays never advance a live-source success/check date.
            report['last_live_success']=state.get('last_success')
        except Exception as error:
            report.update(status='failed',error=str(error))
            if hasattr(error,'refresh_budget'):report['embedding_budget']=error.refresh_budget
            # Do not roll back a successfully published catalogue if the separate contacts phase failed.
            current=evidence_directory(runtime)
            if current!=active:
                committed=json.loads((current/'manifest.json').read_text())
                report['catalogue_publication_committed']=True
                state.update(archives=committed['archives'],last_catalogue_success=committed['last_live_success'],active_snapshot=current.name)
                report['status']='partial'
        report['finished_at']=timestamp()
        state.update(last_attempt=attempt,status=report['status'],last_error=report.get('error'),last_report=report)
        write_json(state_path,state)
        write_json(runtime/'refresh_last_report.json',report)
        return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,default=ROOT/'runtime')
    parser.add_argument('--data',type=Path,default=ROOT/'data')
    parser.add_argument('--force',action='store_true',help='Check now rather than wait for the 30-day gate.')
    parser.add_argument('--offline',action='store_true',help='Validate/rebuild retained archives only; no live-success claim or contact network calls.')
    parser.add_argument('--rebuild',action='store_true',help='Rebuild even if archive hashes match; preserves pilot membership.')
    parser.add_argument('--skip-contacts',action='store_true')
    parser.add_argument('--print-launchd',action='store_true',help='Print a macOS schedule configuration; does not install or start it.')
    parser.add_argument('--status',action='store_true',help='Inspect state without starting a refresh.')
    args=parser.parse_args()
    try:
        if args.print_launchd:
            config={'Label':'eu.researchbridge.refresh','ProgramArguments':[sys.executable,str(ROOT/'scripts/refresh_data.py'),'--runtime',str(args.runtime.resolve()),'--data',str(args.data.resolve())],
                'WorkingDirectory':str(ROOT),'RunAtLoad':True,'StartInterval':86400,
                'StandardOutPath':str(args.runtime.resolve()/'refresh-scheduler.log'),
                'StandardErrorPath':str(args.runtime.resolve()/'refresh-scheduler-error.log')}
            print(plistlib.dumps(config).decode(),end='')
            return
        if args.status:
            path=args.runtime/'refresh_state.json'; result=json.loads(path.read_text()) if path.is_file() else {'status':'never_run'}
            active=evidence_directory(args.runtime)
            if (active/'manifest.json').is_file(): result['active_manifest']=json.loads((active/'manifest.json').read_text())
        else: result=run_refresh(args.runtime,args.data,args.force,args.offline,args.rebuild,not args.skip_contacts)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if result.get('status') in ('failed','partial'):parser.exit(1,'Refresh incomplete; retained data and component outcomes are recorded.\n')
    except (ValueError,OSError,RuntimeError,KeyError,sqlite3.Error) as error:
        parser.exit(1,'Refresh could not start: '+str(error)+'\n')


if __name__=='__main__':
    main()
