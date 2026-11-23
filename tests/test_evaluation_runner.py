"""Frozen adapters, cost accounting, paired review, resume protection and blind exports."""
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import evaluation_runner as runner
from scripts.evaluation_transport import PaidLedger,estimate
from tests.test_outreach import fixture


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.payload={'model':'gpt-5.4-nano-2026-03-17','input':[{'role':'user','content':'Hello'}],'max_output_tokens':100}

    def test_reservation_precedes_provider_and_reported_usage_is_charged(self):
        def provider(*args,**kwargs):
            records=list(self.root.glob('*.json'));self.assertEqual(len(records),1)
            self.assertEqual(json.loads(records[0].read_text())['status'],'started')
            return {'status':'completed','usage':{'input_tokens':100,'output_tokens':20,'input_tokens_details':{'cached_tokens':50}}}
        ledger=PaidLedger(self.root,.5,provider);ledger.run_id='D01-A0';ledger.request('responses',self.payload)
        self.assertAlmostEqual(ledger.summary()['estimated_known_cost_usd'],.000036)
        self.assertEqual(ledger.summary()['physical_provider_attempts'],1)

    def test_too_small_ceiling_prevents_any_paid_attempt(self):
        with patch('scripts.openai_client.request') as api:
            ledger=PaidLedger(self.root,.0000001,api)
            with self.assertRaises(RuntimeError):ledger.request('responses',self.payload)
        api.assert_not_called();self.assertEqual(ledger.summary()['physical_provider_attempts'],0)

    def test_unknown_usage_blocks_subsequent_calls(self):
        with patch('scripts.openai_client.request',side_effect=TimeoutError('Uncertain response')) as api:
            ledger=PaidLedger(self.root,.5,api)
            with self.assertRaises(TimeoutError):ledger.request('responses',self.payload)
            with self.assertRaises(RuntimeError):ledger.request('responses',self.payload)
        self.assertEqual(api.call_count,1);self.assertEqual(ledger.summary()['unknown_or_interrupted_attempts'],1)

    def test_provider_missing_usage_never_becomes_zero_cost(self):
        ledger=PaidLedger(self.root,.5,lambda *a,**k:{'status':'completed'})
        with self.assertRaises(ValueError):ledger.request('responses',self.payload)
        self.assertEqual(ledger.summary()['unknown_or_interrupted_attempts'],1)

    def test_embedding_price_and_unpriced_models(self):
        self.assertAlmostEqual(estimate('text-embedding-3-small',{'total_tokens':1000}),.00002)
        ledger=PaidLedger(self.root,.5,lambda *a,**kw:None)
        with self.assertRaises(ValueError):ledger.request('responses',dict(self.payload,model='unpriced-model'))


@unittest.skipUnless(all((runner.ROOT/p).is_file() for p in ('runtime/researchbridge.db','runtime/rag_pilot.db','runtime/rag_embeddings.db','runtime/evaluation_v1/contacts.db')), 'Historical frozen-run integration requires the optional original V1 runtime archive; current release tests do not use it.')
class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.config=runner.preflight()

    def test_normalisation_preserves_explicit_gap_explanation_without_rewriting_old_outputs(self):
        message={'role':'industry','explanation':'Evidence is missing; market absence is not established.','next_step':'Check appropriate sources.'}
        result={'status':'completed','coverage_gaps':['industry'],'coverage_explanations':[message]}
        self.assertEqual(runner.normalise(result)['coverage_explanations'],[message])
        old={'status':'completed','coverage_gaps':['industry']}
        self.assertEqual(runner.normalise(old)['coverage_explanations'],[])
        self.assertNotIn('coverage_explanations',old)

    def test_preflight_and_frozen_tools_use_original_pilot_date(self):
        source=runner.FrozenSources(self.config);academic=source.academic()
        self.assertEqual(academic.as_of,self.config['academic_as_of'])
        self.assertEqual(str(academic.catalogue),self.config['assets']['researchbridge.db'])
        self.assertEqual(str(source.industry().cache),self.config['assets']['industry_embeddings.json'])
        original=runner.coordinator.AcademicTools
        with source.l4():self.assertEqual(runner.coordinator.AcademicTools().as_of,academic.as_of)
        self.assertIs(runner.coordinator.AcademicTools,original)

    def test_verifier_search_stays_inside_frozen_pilot(self):
        source=runner.FrozenSources(self.config)
        with source.verification():
            report=runner.verify_proposal.read_project('101147440')
            found=runner.verify_proposal.search_projects('heat pump')
        self.assertEqual(report['project']['project_id'],'101147440')
        self.assertLessEqual(len(found['results']),2)

    def test_paired_verification_never_reruns_discovery_or_changes_original(self):
        run,packet,review=fixture();saved={'arm':'A1','result':run,'normalised':{'status':'completed','industry_opportunities':[{'hypothesis':'Possible application'}]}}
        original=copy.deepcopy(saved)
        case={'id':'D05','verify_selected_role':'industry','verify_selected_index':0}
        class Sources:
            @contextmanager
            def verification(self):yield
        with patch.object(runner.verify_proposal,'run_verifier',return_value={'status':'completed','checks':[]}),patch.object(runner.coordinator,'run_coordinator') as discovery:
            result=runner.selected_verification(case,saved,self.config,Sources())
        discovery.assert_not_called();self.assertEqual(saved,original)
        self.assertEqual(result['parent_result_sha256'],runner.digest(run))
        self.assertIn('selected_claim_review',result['normalised'])

    def test_no_selected_proposal_means_no_verifier_call(self):
        case={'id':'D07','verify_selected_role':None,'verify_selected_index':0}
        with patch.object(runner.verify_proposal,'run_verifier') as verifier:
            result=runner.selected_verification(case,{'arm':'A1','result':{'status':'clarification'},'normalised':{}},self.config)
        verifier.assert_not_called();self.assertEqual(result['status'],'not_applicable')

    def test_blind_exports_hide_arms_and_leave_quality_ungraded(self):
        records=[{'case_id':'D01','arm':a,'normalised':{'status':'completed'}} for a in ['A0','A1']]
        runner.export_review(records,self.config['cases'],self.root)
        packets=json.loads((self.root/'review_packets.json').read_text())['packets']
        self.assertTrue(all(set(p)=={'review_id','request','output'} for p in packets))
        grades=json.loads((self.root/'grading_template.json').read_text())
        self.assertTrue(all(g['acceptable'] is None for g in grades['rows']))
        self.assertEqual(len(json.loads((self.root/'review_key.json').read_text())),2)

    def test_dirty_execution_gate_stops_before_provider(self):
        config=dict(self.config,status='commit_required_before_paid_run')
        with patch.object(runner,'preflight',return_value=config),patch('scripts.openai_client.request') as api:
            with self.assertRaises(ValueError):runner.run_development(self.root,.5)
        api.assert_not_called()

    def test_heldout_ids_cannot_be_run_by_development_runner(self):
        with patch.object(runner,'preflight',return_value=dict(self.config,status='ready')),patch('scripts.openai_client.request') as api:
            with self.assertRaises(ValueError):runner.run_development(self.root,.5,['H01'])
        api.assert_not_called()

    def test_interrupted_experiment_is_not_automatically_rerun(self):
        for arm in ['A0','A1']:(self.root/('D07-'+arm+'.started')).write_text('{}')
        with patch.object(runner,'preflight',return_value=dict(self.config,status='ready')),patch.object(runner,'execute_case') as execute:
            with self.assertRaises(ValueError):runner.run_development(self.root,.5,['D07'])
        execute.assert_not_called()

    def test_completed_outputs_resume_without_rerunning_cases(self):
        def execute(case,arm,*args):
            return {'case_id':case['id'],'arm':arm,'result':{'status':'clarification'},'normalised':{'status':'clarification'},'mechanical':{},'human_quality':'pending'}
        with patch.object(runner,'preflight',return_value=dict(self.config,status='ready')),patch.object(runner,'execute_case',side_effect=execute) as calls:
            first=runner.run_development(self.root,.5,['D07']);second=runner.run_development(self.root,.5,['D07'])
        self.assertEqual(calls.call_count,2);self.assertEqual(first['records'],3);self.assertEqual(second['records'],3)
        self.assertEqual(second['ledger']['physical_provider_attempts'],0)


if __name__=='__main__':unittest.main()
