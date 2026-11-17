"""Prepare/check evidence and case fingerprints without calling any model or source endpoint."""
import argparse
from contextlib import closing
import datetime as dt
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess

try:
    from .evidence_paths import CATALOGUE, PILOT, EMBEDDINGS
    from .openai_client import load_environment
except ImportError:
    from evidence_paths import CATALOGUE, PILOT, EMBEDDINGS
    from openai_client import load_environment

ROOT=Path(__file__).resolve().parent.parent
SUITE=ROOT/'data/evaluation'
SPEC_FILES=('evaluation_protocol.json','evaluation_development_cases.json','evaluation_holdout_cases.json','evaluation_workflow_cases.json')
# Previous manifests remain immutable records of their development versions.
FREEZE=SUITE/'evaluation_freeze_manifest_v3.json'
CONTACT_SNAPSHOT=ROOT/'runtime/evaluation_v1/contacts.db'


def file_hash(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def validate_specs(directory=SUITE):
    directory=Path(directory)
    protocol,development,holdout,workflow=[read_json(directory/name) for name in SPEC_FILES]
    all_ids=[];requests=[]
    for split,spec,prefix in [('development',development,'D'),('holdout',holdout,'H')]:
        if spec['split']!=split or spec['status']!='specified_not_executed':raise ValueError('Incorrect case split/status.')
        for case in spec['cases']:
            if not case['id'].startswith(prefix) or not case['required_behaviour'] or not case['must_not_claim']:
                raise ValueError('Case identity or expectations missing.')
            if case['expected_route'] not in ('scientific','industry','both','clarification'):raise ValueError('Invalid route.')
            if case['verify_selected_role'] not in (None,'scientific','industry'):raise ValueError('Invalid selected verification role.')
            if case['expected_route']=='clarification' and (case['reference_project_ids'] or case['reference_industry_ids'] or case['verify_selected_role']):
                raise ValueError('Clarification cannot be seeded with a forced answer.')
            if case['expected_sector']=='other' and case['reference_industry_ids']:raise ValueError('Unsupported-sector case cannot have forced industry positives.')
            all_ids.append(case['id']);requests.append(' '.join(case['request'].casefold().split()))
    if len(all_ids)!=len(set(all_ids)) or len(requests)!=len(set(requests)):raise ValueError('Duplicate case ID or exact normalised request.')
    wf_ids=[c['id'] for c in workflow['cases']]
    if len(wf_ids)!=len(set(wf_ids)) or set(wf_ids)&set(all_ids):raise ValueError('Duplicate workflow ID.')
    counts={'development':len(development['cases']),'holdout':len(holdout['cases']),'workflow':len(workflow['cases'])}
    plan=protocol['run_plan']
    if plan['development_discovery_runs']!=2*counts['development']*plan['development_repetitions'] or plan['holdout_discovery_runs']!=2*counts['holdout']*plan['holdout_repetitions']:
        raise ValueError('Run counts do not match case counts/repetitions.')
    if protocol['status']!='draft_for_review_no_paid_runs':raise ValueError('Unexpected protocol lifecycle; version it explicitly.')
    return counts


def model_input(case,as_of):
    """The future runner must not pass reference IDs, expected routes or scoring criteria to models."""
    return {'request':case['request'],'as_of':as_of}


def snapshot_contacts(source,target,registry):
    """Copy only published contact tables, never private research/message/application history."""
    target=Path(target);target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():raise ValueError('Contact freeze already exists; do not overwrite a frozen version.')
    source_ids=[s['id'] for s in read_json(registry)['sources']]
    with closing(sqlite3.connect(Path(source).resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(target)) as dest,dest:
        dest.execute('CREATE TABLE contacts(id TEXT PRIMARY KEY,source_id TEXT,entity_id TEXT,source_hash TEXT,record_json TEXT,retrieved_at TEXT)')
        dest.execute('CREATE TABLE contact_checks(id INTEGER PRIMARY KEY,source_id TEXT,checked_at TEXT,status TEXT,origin TEXT,source_hash TEXT,error TEXT)')
        placeholders=','.join('?' for _ in source_ids)
        records=src.execute('SELECT * FROM contacts WHERE source_id IN ('+placeholders+') ORDER BY id',source_ids).fetchall()
        checks=src.execute('SELECT * FROM contact_checks WHERE source_id IN ('+placeholders+') ORDER BY id',source_ids).fetchall()
        if not records or not checks:raise ValueError('No retained registered contact evidence to freeze.')
        dest.executemany('INSERT INTO contacts VALUES(?,?,?,?,?,?)',records)
        dest.executemany('INSERT INTO contact_checks VALUES(?,?,?,?,?,?,?)',checks)
    return {'routes_retained':len(records),'checks_retained':len(checks),'origin_notice':'Retained checking origin/status preserved; freezing is not a live verification.'}


def asset(path,label=None):
    path=Path(path).resolve()
    return {'path':label or str(path.relative_to(ROOT.resolve())),'sha256':file_hash(path),'bytes':path.stat().st_size}


def create_freeze(output=FREEZE,contact_target=CONTACT_SNAPSHOT,directory=SUITE):
    output=Path(output)
    if output.exists():raise ValueError('Freeze already exists; create an explicit new version instead of replacing it.')
    counts=validate_specs(directory)
    contacts=snapshot_contacts(ROOT/'runtime/application.db',contact_target,ROOT/'data/contact_sources.json')
    settings=load_environment()
    with closing(sqlite3.connect(PILOT.resolve().as_uri()+'?mode=ro',uri=True)) as pilot:
        metadata=dict(pilot.execute('SELECT key,value FROM metadata'))
        pilot_ids={r[0] for r in pilot.execute('SELECT DISTINCT project_id FROM passages')}
        pilot_counts={'projects':len(pilot_ids),'passages':pilot.execute('SELECT count(*) FROM passages').fetchone()[0]}
    industry=read_json(ROOT/'data/industry_evidence.json');industry_ids={r['id'] for r in industry['records']}
    for filename in SPEC_FILES[1:3]:
        for case in read_json(Path(directory)/filename)['cases']:
            if not set(case['reference_project_ids'])<=pilot_ids or not set(case['reference_industry_ids'])<=industry_ids:
                raise ValueError('Witness references are absent from the frozen search corpus.')
    with closing(sqlite3.connect(CATALOGUE.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        catalogue_counts={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('projects','institutions','participations')}
    with closing(sqlite3.connect(EMBEDDINGS.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        dims=[r[0] for r in db.execute('SELECT DISTINCT dimensions FROM embeddings WHERE model=?',(settings['embedding_model'],))]
    files=[asset(CATALOGUE),asset(PILOT),asset(EMBEDDINGS),asset(ROOT/'runtime/industry_embeddings.json'),asset(ROOT/'data/industry_evidence.json'),asset(ROOT/'data/contact_sources.json'),asset(ROOT/'data/sources.json')]
    files.extend(asset(Path(directory)/name,'data/evaluation/'+name) for name in SPEC_FILES)
    files.append(asset(contact_target,'runtime/evaluation_v1/contacts.db'))
    code=[asset(path) for path in sorted((ROOT/'scripts').glob('*.py'))]
    commit=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True,check=True).stdout.strip()
    manifest={'version':1,'status':'evidence_prepared_execution_not_ready','created_at':dt.datetime.now(dt.timezone.utc).isoformat(),
        'base_commit':commit,'code_notice':'Listed hashes include preparation changes not yet committed. A0/runner remain pending; record a new execution revision/manifest before paid runs. This is evidence/protocol preparation, not an executable benchmark freeze.',
        'effective_as_of':dt.date.today().isoformat(),'pilot_construction_as_of':metadata['as_of'],'pilot_corpus_fingerprint':metadata['corpus_fingerprint'],
        'models':{'generation':settings['generation_model'],'embedding':settings['embedding_model'],'embedding_dimensions_present':dims},
        'counts':{'cases':counts,'catalogue':catalogue_counts,'pilot':pilot_counts,'industry_records':len(industry_ids),'industry_sectors':sorted({r['sector'] for r in industry['records']}),'contacts':contacts},
        'assets':files,'source_code':code,'refresh_policy':'No refresh/live web/contact checks during quality runs. Use explicit frozen paths and temporary copies for workflow writes.',
        'training_adaptation':'No training or new embeddings in this preparation. Existing optional query adapter disabled.',
        'execution_gate_pending':['Protocol/reference-label review','Same-tools A0 baseline and evaluation adapters','Committed execution revision and freeze','Provider/pricing/spending preflight'],
        'paid_calls':0,'evaluation_runs':0}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return manifest


def check_freeze(path=FREEZE):
    manifest=read_json(path)
    counts=validate_specs(Path(path).parent)
    for record in manifest['assets']+manifest['source_code']:
        target=ROOT/record['path']
        if not target.is_file() or file_hash(target)!=record['sha256']:
            raise ValueError('Frozen artifact changed/missing: '+record['path'])
    if 'models' in manifest:
        settings=load_environment()
        if settings['generation_model']!=manifest['models']['generation'] or settings['embedding_model']!=manifest['models']['embedding']:
            raise ValueError('Configured model changed; inspect/version settings before evaluation.')
    return {'status':'prepared_not_execution_ready','fingerprints_match':True,'cases':counts,
        'paid_calls':0,'evaluation_runs':0,'pending':manifest['execution_gate_pending']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Read-only verification of prepared fingerprints.')
    parser.add_argument('--output',type=Path,default=FREEZE)
    parser.add_argument('--contact-snapshot',type=Path,default=CONTACT_SNAPSHOT)
    args=parser.parse_args()
    try:
        result=check_freeze(args.output) if args.check else create_freeze(args.output,args.contact_snapshot)
        print(json.dumps(result if args.check else {'status':result['status'],'counts':result['counts'],'paid_calls':0},indent=2))
    except (ValueError,OSError,KeyError,sqlite3.Error,subprocess.CalledProcessError) as error:
        parser.exit(1,'Evaluation preparation failed: '+str(error)+'\n')


if __name__=='__main__':main()
