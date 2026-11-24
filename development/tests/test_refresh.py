"""Refresh transactions, publication, cache reuse and source-check truthfulness."""
from contextlib import closing
import csv
import datetime as dt
import io
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts.build_coverage_inventory import build_inventory
from scripts.build_database import build_database
from scripts.prepare_rag_pilot import prepare
from scripts.rag_pilot import passages, document_text, content_key, cache_connection, index_embeddings
from scripts.openai_client import load_environment
from scripts.refresh_data import (run_refresh, file_hash, exclusive_refresh, due,
    evidence_directory, write_json, ROR_LATEST, acquire, baseline)
from scripts.application_store import ApplicationStore


def csv_text(rows):
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=list(rows[0]),delimiter=';',quoting=csv.QUOTE_ALL,lineterminator='\n')
    writer.writeheader();writer.writerows(rows);return out.getvalue()


def archive(path, projects):
    organisations=[{'projectID':p['id'],'organisationID':'999','name':'Example University','country':'FI',
        'activityType':'HES','role':'coordinator','endOfParticipation':'false','active':'true','organizationURL':'https://example.org'} for p in projects]
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('project.csv',csv_text(projects));z.writestr('organization.csv',csv_text(organisations))


def fake_index(db,cache):
    rows,_,_=passages(db);model=load_environment()['embedding_model'];new=0
    with closing(cache_connection(cache)) as c,c:
        for row in rows:
            key=content_key(document_text(row))
            if not c.execute('SELECT 1 FROM embeddings WHERE model=? AND content_hash=?',(model,key)).fetchone():
                c.execute('INSERT INTO embeddings VALUES(?,?,?,?)',(model,key,'[1.0,0.0]',2));new+=1
    return {'model':model,'new_embeddings':new,'dimensions':2,'notice':'Synthetic vectors for control tests only; no embedding API call.'}


class ReplayHTTP:
    def __init__(self, data, replacements=None, conditional=False):
        self.data=data;self.replacements=replacements or {};self.calls=[];self.conditional=conditional
    def json(self,url):
        assert url==ROR_LATEST
        path=self.data/'raw/ror-fixture.zip'
        return {'hits':{'hits':[{'conceptrecid':'6347574','doi':'10.5281/zenodo.fixture','files':[
            {'key':'v2.fixture.zip','checksum':'md5:'+file_hash(path,'md5'),
             'links':{'self':'https://zenodo.org/fixture.zip'}}]}]}}
    def download(self,url,target,headers):
        self.calls.append((url,headers))
        if self.conditional and headers:return {'status':304}
        name=url.rsplit('/',1)[-1];source=self.replacements.get(name,self.data/'raw'/name)
        shutil.copy2(source,target);return {'status':200,'etag':'"'+file_hash(target)+'"','last_modified':'Mon, 16 Nov 2026 00:00:00 GMT'}


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.data=self.root/'data';self.raw=self.data/'raw';self.raw.mkdir(parents=True)
        self.runtime=self.root/'runtime';self.runtime.mkdir()
        ror=[{'id':'https://ror.org/fixture','status':'active','locations':[{'geonames_details':{'continent_code':'EU','country_code':'FI','country_name':'Finland'}}],
            'names':[{'value':'Example University','types':['ror_display']}],'types':['education'],'domains':['example.org'],
            'links':[{'type':'website','value':'https://example.org'}],'relationships':[]}]
        with zipfile.ZipFile(self.raw/'ror-fixture.zip','w') as z:z.writestr('v2-ror-data.json',json.dumps(ror))
        self.projects={}
        for index,name in enumerate(['cordis-horizon.zip','cordis-h2020.zip','cordis-fp7.zip']):
            records=[{'id':str(100+index*10+i),'acronym':'TEST','title':'Forest study '+str(i),
                'objective':'Research methods for forest point clouds with limited labels. Study number '+str(index*10+i),
                'startDate':'2024-01-01','endDate':'2030-12-31','status':'SIGNED','contentUpdateDate':'2026-11-16 00:00:00','keywords':'forestry'} for i in range(7)]
            self.projects[name]=records;archive(self.raw/name,records)
        sources=[]
        for name in ['cordis-horizon.zip','cordis-h2020.zip','cordis-fp7.zip','ror-fixture.zip']:
            sources.append({'path':'raw/'+name,'sha256':file_hash(self.raw/name),
                'download_url':'https://zenodo.org/fixture.zip' if name.startswith('ror') else 'https://cordis.europa.eu/'+name,
                'source_page':'https://doi.org/10.5281/zenodo.fixture' if name.startswith('ror') else 'https://cordis.europa.eu'})
        write_json(self.data/'sources.json',{'archives':sources})
        build_inventory(self.raw,self.data/'processed',ror_archive='ror-fixture.zip',ror_release='fixture',expected_md5=file_hash(self.raw/'ror-fixture.zip','md5'))
        build_database(self.data/'processed',self.runtime/'researchbridge.db')
        spec=self.root/'cases.json';write_json(spec,{'as_of':'2026-11-16','cases':[]})
        prepare(self.runtime/'researchbridge.db',self.runtime/'rag_pilot.db',self.root/'pilot.json',spec,size=20)
        fake_index(self.runtime/'rag_pilot.db',self.runtime/'rag_embeddings.db')
        self.store=ApplicationStore(self.runtime/'application.db');self.store.begin_run('saved_research',{'abstract':'Preserve me'})
        from tests.test_outreach import fixture
        run,packet,review=fixture();rid=self.store.import_run(run)
        selected=self.store.select(rid,'industry',0,packet,review)
        message=self.store.create_message(selected,'demo@example.org','Reviewed draft','Preserve the exact approved content.')
        self.store.approve_message(message['message_id'],1,message['content_hash'],True)
        self.before_app=file_hash(self.store.path)

    def run_refresh(self,**kwargs):
        return run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=ReplayHTTP(self.data),embedder=fake_index,**kwargs)

    def change(self,name='cordis-horizon.zip'):
        records=[dict(p) for p in self.projects[name]]
        # Change a member guaranteed to be in the 20-of-21 pilot.
        ids={r['project_id'] for r in passages(self.runtime/'rag_pilot.db')[0]}
        record=next(r for r in records if r['id'] in ids)
        record['objective']+=' A synthetic changed objective.'
        destination=self.root/'changed.zip';archive(destination,records)
        return destination,record['id']

    def test_unchanged_archives_do_not_rebuild_or_call_embeddings(self):
        with patch('scripts.refresh_data.build_inventory') as build,patch('scripts.refresh_data.index_embeddings') as index:
            result=self.run_refresh()
        self.assertEqual(result['status'],'completed');self.assertEqual(result['catalogue']['status'],'unchanged')
        build.assert_not_called();index.assert_not_called();self.assertFalse((self.runtime/'evidence_current').exists())
        self.assertEqual(file_hash(self.store.path),self.before_app)
        empty=self.root/'empty-runtime'
        result=run_refresh(empty,self.data,force=True,include_contacts=False,http=ReplayHTTP(self.data),embedder=fake_index)
        self.assertEqual(result['status'],'failed');self.assertIn('Initial evidence files missing',result['error'])

    def test_conditional_recheck_reuses_validated_archive(self):
        self.run_refresh()
        http=ReplayHTTP(self.data,conditional=True)
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=http,embedder=fake_index)
        self.assertEqual(result['catalogue']['status'],'unchanged')
        self.assertEqual(len(http.calls),3);self.assertTrue(all('If-None-Match' in h for _,h in http.calls))

    def test_changed_archive_publishes_consistent_bundle_and_embeds_only_changed_passage(self):
        changed,identifier=self.change();http=ReplayHTTP(self.data,{'cordis-horizon.zip':changed})
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=http,embedder=fake_index)
        self.assertEqual(result['status'],'completed');self.assertEqual(result['catalogue']['new_embeddings'],1)
        active=evidence_directory(self.runtime);self.assertNotEqual(active,self.runtime)
        self.assertEqual(len(passages(active/'rag_pilot.db')[0]),20)
        self.assertEqual({r['project_id'] for r in passages(active/'rag_pilot.db')[0]}, {r['project_id'] for r in passages(self.runtime/'rag_pilot.db')[0]})
        with closing(sqlite3.connect(active/'researchbridge.db')) as db:
            self.assertIn('synthetic changed',db.execute('SELECT objective FROM projects WHERE project_id=?',(identifier,)).fetchone()[0])
            self.assertEqual(db.execute("SELECT count(*) FROM project_search WHERE project_search MATCH 'synthetic'").fetchone()[0],1)
        with closing(sqlite3.connect(active/'rag_pilot.db')) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM passage_search WHERE passage_search MATCH 'synthetic'").fetchone()[0],1)
        self.assertEqual(file_hash(self.store.path),self.before_app)
        self.assertTrue((active/'manifest.json').is_file());self.assertTrue((self.runtime/'researchbridge.db').is_file())
        with self.assertRaises(ValueError):index_embeddings(active/'rag_pilot.db',active/'rag_embeddings.db')

    def test_rebuild_with_identical_content_reuses_all_vectors(self):
        result=self.run_refresh(offline=True,rebuild=True)
        self.assertEqual(result['catalogue']['new_embeddings'],0)
        self.assertIsNone(result['last_live_success'])
        state=json.loads((self.runtime/'refresh_state.json').read_text());self.assertNotIn('last_success',state)
        self.assertEqual(json.loads((evidence_directory(self.runtime)/'manifest.json').read_text())['origin'],'offline_replay')

    def test_failure_before_publication_preserves_old_view_and_success_marker(self):
        self.run_refresh();state=json.loads((self.runtime/'refresh_state.json').read_text());success=state['last_success']
        def fail(phase):
            if phase=='before_publication':raise RuntimeError('Synthetic interruption')
        result=self.run_refresh(rebuild=True,hook=fail)
        self.assertEqual(result['status'],'failed');self.assertEqual(evidence_directory(self.runtime),self.runtime)
        self.assertEqual(json.loads((self.runtime/'refresh_state.json').read_text())['last_success'],success)
        self.assertEqual(file_hash(self.store.path),self.before_app)

    def test_embedding_failure_never_publishes_partial_bundle(self):
        changed,_=self.change();http=ReplayHTTP(self.data,{'cordis-horizon.zip':changed})
        def failed(*args):raise RuntimeError('Embedding provider unavailable')
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=http,embedder=failed)
        self.assertEqual(result['status'],'failed');self.assertIn('embedding_budget',result)
        self.assertEqual(evidence_directory(self.runtime),self.runtime)
        self.assertFalse((self.runtime/'evidence_current').exists())

    def test_corrupt_download_and_modified_retained_archive_fail_closed(self):
        bad=self.root/'bad.zip';bad.write_bytes(b'not a zip')
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=ReplayHTTP(self.data,{'cordis-horizon.zip':bad}),embedder=fake_index)
        self.assertEqual(result['status'],'failed')
        (self.raw/'cordis-horizon.zip').write_bytes(b'corrupted retained copy')
        result=self.run_refresh(offline=True)
        self.assertEqual(result['status'],'failed');self.assertIn('Retained archive',result['error'])

    def test_missing_pilot_member_requires_manual_review(self):
        ids={r['project_id'] for r in passages(self.runtime/'rag_pilot.db')[0]}
        records=[dict(p) for p in self.projects['cordis-horizon.zip']]
        removed=next(r for r in records if r['id'] in ids);records.remove(removed)
        changed=self.root/'missing.zip';archive(changed,records)
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=ReplayHTTP(self.data,{'cordis-horizon.zip':changed}),embedder=fake_index)
        self.assertEqual(result['status'],'failed');self.assertIn('Pilot member missing',result['error'])

    def test_ror_publisher_checksum_failure_preserves_working_data(self):
        http=ReplayHTTP(self.data);metadata=http.json(ROR_LATEST);metadata['hits']['hits'][0]['files'][0]['checksum']='md5:'+'0'*32
        http.json=lambda url:metadata
        http.replacements['fixture.zip']=self.raw/'ror-fixture.zip'
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=http,embedder=fake_index)
        self.assertEqual(result['status'],'failed');self.assertIn('checksum mismatch',result['error'])

    def test_crash_after_publication_leaves_complete_snapshot_and_recovers_provenance(self):
        class Crash(BaseException):pass
        def crash(phase):
            if phase=='after_catalogue':raise Crash()
        with self.assertRaises(Crash):self.run_refresh(rebuild=True,hook=crash)
        active=evidence_directory(self.runtime);self.assertNotEqual(active,self.runtime)
        manifest=json.loads((active/'manifest.json').read_text());self.assertEqual(len(manifest['archives']),4)
        self.assertEqual(len(passages(active/'rag_pilot.db')[0]),20)
        # Retry reads the committed manifest rather than an unfinished audit state.
        result=self.run_refresh();self.assertEqual(result['status'],'completed')
        self.assertEqual(file_hash(self.store.path),self.before_app)

    def test_monthly_due_gate_and_offline_do_not_claim_live_checks(self):
        self.run_refresh()
        with patch.object(ReplayHTTP,'json',side_effect=AssertionError('No HTTP when not due')):
            result=run_refresh(self.runtime,self.data,include_contacts=False,http=ReplayHTTP(self.data),embedder=fake_index)
        self.assertEqual(result['status'],'not_due')
        self.assertTrue(due('2020-01-01T00:00:00+00:00'))
        self.assertFalse(due(dt.datetime.now(dt.timezone.utc).isoformat()))
        with patch.object(ReplayHTTP,'json',side_effect=AssertionError('No HTTP offline')):
            self.assertEqual(self.run_refresh(offline=True)['status'],'completed')

    def test_contacts_failure_reports_partial_without_rolling_back_published_catalogue(self):
        changed,_=self.change()
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=True,http=ReplayHTTP(self.data,{'cordis-horizon.zip':changed}),embedder=fake_index,
            contact_refresher=lambda runtime:{'status':'partial','notice':'One official page unavailable.'})
        self.assertEqual(result['status'],'partial');self.assertTrue(result['catalogue']['published'])
        self.assertIsNone(result['last_live_success']);self.assertNotEqual(evidence_directory(self.runtime),self.runtime)

    def test_concurrent_refresh_cannot_acquire_lock(self):
        with exclusive_refresh(self.runtime):
            with self.assertRaises(RuntimeError):self.run_refresh()

    def test_offline_replay_never_checks_contacts(self):
        def forbidden(runtime):raise AssertionError('Offline mode must not check contacts.')
        result=run_refresh(self.runtime,self.data,offline=True,include_contacts=True,http=ReplayHTTP(self.data),embedder=fake_index,contact_refresher=forbidden)
        self.assertEqual(result['contacts']['status'],'skipped')
        self.assertIsNone(result['last_live_success'])

    def test_missing_vector_after_indexing_refuses_publication(self):
        changed,_=self.change()
        def incomplete(db,cache):return {'new_embeddings':0}
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=ReplayHTTP(self.data,{'cordis-horizon.zip':changed}),embedder=incomplete)
        self.assertEqual(result['status'],'failed');self.assertIn('incomplete',result['error'])
        self.assertEqual(evidence_directory(self.runtime),self.runtime)

    def test_unexpected_304_without_prior_validators_fails_closed(self):
        http=ReplayHTTP(self.data);http.download=lambda *args:{'status':304}
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=http,embedder=fake_index)
        self.assertEqual(result['status'],'failed');self.assertIn('Unexpected conditional',result['error'])

    def test_large_count_drop_is_rejected(self):
        records=self.projects['cordis-horizon.zip'][:1];changed=self.root/'drop.zip';archive(changed,records)
        result=run_refresh(self.runtime,self.data,force=True,include_contacts=False,http=ReplayHTTP(self.data,{'cordis-horizon.zip':changed}),embedder=fake_index)
        self.assertEqual(result['status'],'failed');self.assertIn('count change',result['error'])


if __name__=='__main__':unittest.main()
