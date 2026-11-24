"""Offline replay fails closed; retrospective grading cannot masquerade as fresh evaluation."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
import urllib.request
from unittest.mock import patch
from scripts.offline_assessment import ExactReplay,no_network,historical_records,grade_historical,citation_audit,replay_coordinator,ROOT


class OfflineAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)

    def recording(self,name,request,response):
        (self.root/(name+'.json')).write_text(json.dumps(request))
        (self.root/(name+'-response.json')).write_text(json.dumps(response))

    def test_exact_request_only_with_no_live_fallback(self):
        payload={'model':'test','input':'Original input'};response={'status':'completed','usage':{'input_tokens':3}}
        self.recording('X-responses-one',payload,response);replay=ExactReplay(self.root,'X')
        with no_network():
            self.assertEqual(replay.request('responses',payload),response)
            with self.assertRaises(RuntimeError):replay.request('responses',dict(payload,input='Changed input'))
        self.assertEqual(len(replay.calls),1)

    def test_ambiguous_recordings_are_not_selected_by_quality(self):
        payload={'model':'test','input':'Same input'}
        self.recording('X-responses-one',payload,{'output':'one'})
        self.recording('X-responses-two',payload,{'output':'different'})
        with self.assertRaises(ValueError):ExactReplay(self.root,'X')

    def test_network_guard_blocks_unexpected_http(self):
        with no_network():
            with self.assertRaises(AssertionError):urllib.request.urlopen('https://example.org')

    def test_historical_grades_cover_exactly_all_saved_cases(self):
        records,cases=historical_records();self.assertEqual(len(records),12)
        grades=grade_historical(records,ROOT/'data/evaluation/historical_review_v1.json')
        self.assertEqual(len(grades['reviews']),12);self.assertFalse(grades['independent'])
        self.assertTrue(all(r['independent_acceptability'] is None and not r['primary_benchmark_result'] for r in grades['reviews']))
        path=self.root/'grades.json';data=json.loads((ROOT/'data/evaluation/historical_review_v1.json').read_text());data['reviews']=data['reviews'][:-1];path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):grade_historical(records,path)

    def test_na_scores_require_a_reason(self):
        records,_=historical_records();data=json.loads((ROOT/'data/evaluation/historical_review_v1.json').read_text())
        row=next(r for r in data['reviews'] if r['case_id']=='I03');row['na_reasons']={}
        path=self.root/'grades.json';path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):grade_historical(records,path)

    @unittest.skipUnless((ROOT/'runtime/coordinator_api_replay').is_dir() and (ROOT/'runtime/rag_pilot.db').is_file(), 'Exact historical transport replay requires its optional archived responses and original pilot.')
    def test_historical_prompt_drift_stops_without_live_fallback(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':''}),no_network():
            replay=replay_coordinator()
        self.assertEqual(replay['checks_passed'],1)
        by_id={r['case_id']:r for r in replay['runs']}
        for case in ['C04']:
            self.assertTrue(by_id[case]['matches_saved_user_facing_output'])
        # Planner schemas now constrain query lengths, so old payloads
        # must fail exact matching rather than borrow a similar saved response.
        for case in ['C01','C02','C03']:
            self.assertFalse(by_id[case]['matches_saved_user_facing_output'])
        self.assertLess(sum(r['recorded_requests_reused'] for r in replay['runs']),25)
        self.assertEqual(replay['new_paid_calls'],0)
        self.assertFalse(replay['live_latency_measured'])

    def test_reexport_preserves_reviewer_notes_and_rejects_changed_answers(self):
        from scripts.evaluation_runner import export_review
        records=[{'case_id':'A01','arm':'historical_scientific','normalised':{'status':'recommendations'}}]
        cases=[{'id':'A01','request':'Compare research methods.'}]
        export_review(records,cases,self.root)
        path=self.root/'grading_template.json';grades=json.loads(path.read_text())
        grades['rows'][0]['reviewer']='Independent teammate'
        grades['rows'][0]['scores']['task_fit']=1
        grades['rows'][0]['source_review_notes']=['Check the proposed prerequisites.']
        path.write_text(json.dumps(grades))
        export_review(records,cases,self.root)
        self.assertEqual(json.loads(path.read_text()),grades)
        records[0]['normalised']['status']='changed'
        with self.assertRaises(ValueError):export_review(records,cases,self.root)
        self.assertEqual(json.loads(path.read_text()),grades)

    def test_citation_existence_and_source_membership_are_checked_not_assumed(self):
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE projects(project_id TEXT,objective TEXT,updated_at TEXT)')
            db.execute('INSERT INTO projects VALUES(?,?,?)',('123','A retained research plan.','2026-11-16'))
            db.execute('CREATE TABLE participations(project_id TEXT,name TEXT,country TEXT,role TEXT)')
            record={'normalised':{'scientific_recommendations':[{'project_id':'123','evidence':[{'sentence_id':'s1','quote':'Invented resource access.',
                'passage_id':'project:123:objective','source_updated_at':'2026-11-16'}],
                'academic_participants':[{'name':'Invented University','country':'FI','role':'coordinator'}]}],'industry_opportunities':[]}}
            audit=citation_audit(record,db,{})
        self.assertFalse(audit['scientific_citations'][0]['quote_matches_retained_objective'])
        self.assertTrue(audit['scientific_citations'][0]['source_reference_matches_entity'])
        self.assertFalse(audit['participants'][0]['membership_evidenced'])


if __name__=='__main__':unittest.main()
