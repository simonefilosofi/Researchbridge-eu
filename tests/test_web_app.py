"""Local UI integration: recorded provenance, approval, idempotency and origin checks."""
import copy
from email.message import Message
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from scripts.web_app import WebApplication,handler
from scripts.verify_proposal import packet_from_run,digest,VerificationSources
from tests.test_outreach import fixture

class WebApplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.app=WebApplication(self.root/'app.db',self.root/'state');self.addCleanup(self.app.executor.shutdown)
        self.run,self.packet,self.review=fixture()

    def save_example(self):
        run=copy.deepcopy(self.run);p=run['specialists']['industry']['findings']['opportunities'][0]
        p['evidence']={'problem':[{'id':'forest_centre_industry_problem_1'}],
          'solution':[{'id':'arbonaut_inventory_existing_solution_1'}],
          'constraint':[{'id':'arbonaut_methods_adoption_constraint_1'}]}
        packet=packet_from_run(run,'industry');review=copy.deepcopy(self.review);review['packet_hash']=digest(packet)
        source=VerificationSources(packet['source_refs']);review['source_hashes']={r:digest(source.canonical(r)) for r in packet['source_refs']}
        out=self.root/'runtime/evaluation_development_v4';out.mkdir(parents=True)
        (out/'D05-A1.json').write_text(json.dumps({'result':run}))
        (out/'D05-A2.json').write_text(json.dumps({'selection':{'role':'industry','index':0},'verification':review,'parent_result_sha256':digest(run)}))
        rid=self.app.store.begin_run('recorded_example',{'case':'D05'});self.app.store.finish_run(rid,'completed',run)
        return rid

    def test_recorded_review_and_template_to_mock_send_with_no_provider_calls(self):
        rid=self.save_example()
        with patch('scripts.web_app.ROOT',self.root):result=self.app.review(rid,'industry',0,True)
        message=self.app.draft({'selection_id':result['selection_id'],'sender':'Demo Researcher','recipient':'researcher@example.org','recipient_confirmed':True,'mode':'template'})
        with self.assertRaises(ValueError):self.app.api('/api/mock-send',{'id':message['message_id'],'version':1,'hash':message['content_hash']})
        approved=self.app.api('/api/approve',{'id':message['message_id'],'version':1,'hash':message['content_hash'],'reviewed':True})
        sent=self.app.api('/api/mock-send',{'id':approved['message_id'],'version':1,'hash':approved['content_hash']})
        self.assertEqual(sent['state'],'ACCEPTED');self.assertTrue(sent['simulation'])
        self.assertEqual(self.app.ledger.summary()['physical_provider_attempts'],0)

    def test_changed_recorded_parent_is_rejected_without_weakening_freshness(self):
        rid=self.save_example()
        with self.app.store.connection(True) as c:
            row=c.execute('SELECT output_json FROM runs WHERE id=?',(rid,)).fetchone();changed=json.loads(row[0]);changed['intake']['scientific_task']='Changed task'
            c.execute('UPDATE runs SET output_json=? WHERE id=?',(json.dumps(changed),rid))
        with patch('scripts.web_app.ROOT',self.root),self.assertRaisesRegex(ValueError,'parent investigation changed'):
            self.app.review(rid,'industry',0,True)

    def test_edit_clears_review_and_old_hash_cannot_be_sent(self):
        rid=self.app.store.import_run(self.run);sid=self.app.store.select(rid,'industry',0,self.packet,self.review)
        m=self.app.draft({'selection_id':sid,'sender':'Demo Researcher','recipient':'researcher@example.org','recipient_confirmed':True,'mode':'template'})
        self.app.api('/api/approve',{'id':m['message_id'],'version':1,'hash':m['content_hash'],'reviewed':True})
        edited=self.app.api('/api/edit',{'id':m['message_id'],'version':1,'recipient':m['recipient'],'subject':'Changed subject','body':m['body']})
        self.assertEqual(edited['state'],'DRAFT');self.assertEqual(edited['version'],2)
        with self.assertRaises(ValueError):self.app.api('/api/mock-send',{'id':m['message_id'],'version':1,'hash':m['content_hash']})

    def test_existing_draft_is_returned_without_another_model_call(self):
        rid=self.app.store.import_run(self.run);sid=self.app.store.select(rid,'industry',0,self.packet,self.review)
        fields={'selection_id':sid,'sender':'Demo','recipient':'researcher@example.org','recipient_confirmed':True,'mode':'template'}
        first=self.app.draft(fields)
        with patch('scripts.web_app.outreach.generate_email') as generate:
            again=self.app.draft(dict(fields,mode='model'))
        self.assertEqual(first['message_id'],again['message_id']);generate.assert_not_called()

    def test_job_request_id_prevents_duplicate_investigation(self):
        with patch('scripts.web_app.coordinator.run_coordinator',return_value={'status':'completed'}) as research:
            first=self.app.api('/api/investigate',{'request':'Research task.','request_id':'same-request-001'})
            second=self.app.api('/api/investigate',{'request':'Research task.','request_id':'same-request-001'})
            self.app.executor.shutdown(wait=True)
        self.assertEqual(first,second);research.assert_called_once()
        with self.assertRaises(ValueError):self.app.api('/api/investigate',{'request':'Different task.','request_id':'same-request-001'})

    def test_origin_policy_rejects_external_and_rebound_hosts(self):
        cls=handler(self.app);h=object.__new__(cls);h.server=SimpleNamespace(server_port=8765)
        for host,origin,expected in [('127.0.0.1:8765','http://127.0.0.1:8765',True),('localhost:8765','https://evil.example',False),('evil.example:8765',None,False),('localhost:8765','http://localhost:9999',False)]:
            h.headers=Message();h.headers['Host']=host
            if origin:h.headers['Origin']=origin
            self.assertEqual(h.local(),expected)

    def test_unconfirmed_manual_recipient_cannot_start_draft(self):
        rid=self.app.store.import_run(self.run);sid=self.app.store.select(rid,'industry',0,self.packet,self.review)
        with self.assertRaises(ValueError):self.app.draft({'selection_id':sid,'sender':'Demo','recipient':'researcher@example.org','mode':'template'})
