"""Claim completeness, canonical evidence, version binding and selective invocation."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts.verify_proposal import validate_packet, validate_checks, run_verifier, verification_is_current, packet_from_run, VerificationSources, verification_schema, CHECK, PLAN, validate_decision
from scripts.execution_budget import RunBudget, budget_scope


def packet():
    return {'proposal_id':'proposal-A','proposal_version':1,'profile_version':1,
        'profile':{'scientific_task':'Imaging research'},'proposal':{'rationale':'The project plans imaging research.'},
        'claims':[{'id':'claim-A','text':'The project plans imaging research.','kind':'factual'}],
        'source_refs':['source-A']}


class FakeSources:
    def __init__(self):
        self.read={};self.records={'source-A':{'id':'source-A','text':'The project plans imaging research.',
            'source_url':'https://example.org/source','representation':'project_objective','metadata':{}}}
    def canonical(self,reference):return copy.deepcopy(self.records[reference])
    def read_source(self,refs):
        for ref in refs:self.read[ref]=self.canonical(ref)
        return list(self.read.values())


def plan_reply(plan):
    fields=('action','reason') if plan['action']=='finish' else ('action','query','scope','sector','reason')
    return {'decision':{key:plan[key] for key in fields}}


def checks(status='supported',refs=None):
    return {'checks':[{'claim_id':'claim-A','status':status,'evidence_ids':refs or ['source-A'],
             'reason':'Original source explicitly describes a plan.','remaining_checks':[] if status=='supported' else ['Check primary evidence.']}]}


class VerificationTests(unittest.TestCase):
    def run_mock(self,proposal=None,store=None):
        store=store or FakeSources();proposal=proposal or packet()
        plan={'action':'finish','query':'','scope':'academic','sector':'other','reason':'Source suffices for source-bound judgment.'}
        with patch('scripts.verify_proposal.structured_response',side_effect=[(plan_reply(plan),{},'test'),(checks(),{},'test')]):
            return run_verifier(proposal,sources=store,model='test')

    def test_finish_schema_excludes_unused_search_fields_with_same_token_budget(self):
        variants=PLAN['properties']['decision']['anyOf']
        finish=next(v for v in variants if v['properties']['action']['enum']==['finish'])
        self.assertEqual(set(finish['properties']),{'action','reason'})
        self.assertFalse(finish['additionalProperties'])
        plan={'decision':{'action':'finish','reason':'Read evidence suffices.'}}
        with patch('scripts.verify_proposal.structured_response',side_effect=[(plan,{},'test'),(checks(),{},'test')]) as model:
            result=run_verifier(packet(),sources=FakeSources(),model='test')
        self.assertEqual(result['status'],'completed')
        self.assertEqual(model.call_args_list[0].args[3],500)
        self.assertEqual(result['search_decision'],plan['decision'])

    def test_finish_cannot_hide_a_query_and_search_text_must_be_bounded(self):
        cases=[{'decision':{'action':'finish','reason':'Enough evidence.','query':'unused'}},
            {'decision':{'action':'finish','reason':'text\t'*20}},
            {'decision':{'action':'search_knowledge','reason':'Check missing conditions.','query':'x'*251,'scope':'industry','sector':'heat_pumps'}},
            {'decision':{'action':'search_knowledge','reason':'Check missing conditions.','query':' ','scope':'industry','sector':'heat_pumps'}}]
        for value in cases:
            with self.assertRaises(ValueError):validate_decision(value)

    def test_original_whitespace_failure_is_preserved_without_retry_or_salvage(self):
        path=Path(__file__).parent/'fixtures/verifier_incomplete_v3.json'
        response=json.loads(path.read_text())
        with patch('scripts.openai_client.request',return_value=response) as model:
            result=run_verifier(packet(),sources=FakeSources(),model='test')
        model.assert_called_once();self.assertEqual(result['status'],'incomplete')
        self.assertIn('incomplete',result['error']);self.assertIsNone(result['checks'])
        self.assertFalse(result['outreach_authorised'])

    def test_changed_packet_profile_proposal_version_or_source_invalidates_review(self):
        store=FakeSources();original=packet();report=self.run_mock(original,store)
        self.assertTrue(verification_is_current(report,original,store))
        for field in ('proposal_version','profile_version'):
            changed=copy.deepcopy(original);changed[field]+=1
            self.assertFalse(verification_is_current(report,changed,store))
        changed=copy.deepcopy(original);changed['proposal']['rationale']='A changed claim.'
        self.assertFalse(verification_is_current(report,changed,store))
        changed=copy.deepcopy(original);changed['profile']['scientific_task']='A different research topic.'
        self.assertFalse(verification_is_current(report,changed,store))
        store.records['source-A']['text']='Source changed.'
        self.assertFalse(verification_is_current(report,original,store))

    def test_completed_review_never_authorises_outreach(self):
        report=self.run_mock();self.assertEqual(report['status'],'completed');self.assertFalse(report['outreach_authorised'])

    def test_missing_duplicate_or_unknown_claims_are_rejected(self):
        for value in [{'checks':[]},{'checks':checks()['checks']*2},
                      {'checks':[dict(checks()['checks'][0],claim_id='unknown')]}]:
            with self.assertRaises(ValueError):validate_checks(value,packet(),FakeSources().records)

    def test_unread_citation_and_unverified_without_checks_are_rejected(self):
        with self.assertRaises(ValueError):validate_checks(checks(refs=['invented']),packet(),FakeSources().records)
        value=checks('unverified');value['checks'][0]['remaining_checks']=[]
        with self.assertRaises(ValueError):validate_checks(value,packet(),FakeSources().records)

    def test_future_hypotheses_cannot_be_marked_supported(self):
        value=packet();value['claims'][0]['kind']='hypothesis'
        with self.assertRaises(ValueError):validate_checks(checks(),value,FakeSources().records)

    def test_schema_binds_status_to_each_claim_id_and_preserves_factual_choices(self):
        value=packet();value['claims']=[{'id':kind,'text':'A source statement or proposed activity.','kind':kind}
            for kind in ['factual','mixed','hypothesis']]
        schema=verification_schema(value,['source-A'])
        array=schema['properties']['checks'];variants=array['items']['anyOf']
        self.assertEqual((array['minItems'],array['maxItems']),(3,3))
        self.assertEqual(len(variants),3)
        for variant in variants:
            fields=variant['properties'];claim=fields['claim_id']['enum']
            self.assertEqual(len(claim),1)
            statuses=set(fields['status']['enum'])
            self.assertEqual(statuses,{'contradicted','unverified'} if claim==['hypothesis'] else {'supported','contradicted','unverified'})
            self.assertEqual(fields['evidence_ids']['items']['enum'],['source-A'])
            self.assertFalse(variant['additionalProperties'])
        self.assertIn('supported',CHECK['properties']['status']['enum'])

    def test_run_sends_claim_constraints_and_keeps_hypotheses_unverified(self):
        value=packet();value['claims'].append({'id':'future','text':'A company could buy this method.','kind':'hypothesis'})
        answer=checks();answer['checks'].append({'claim_id':'future','status':'unverified','evidence_ids':[],
            'reason':'The retained plan does not establish buyer interest.','remaining_checks':['Interview the stakeholder.']})
        plan={'action':'finish','query':'','scope':'academic','sector':'other','reason':'Read sources suffice.'}
        with patch('scripts.verify_proposal.structured_response',side_effect=[(plan_reply(plan),{},'test'),(answer,{},'test')]) as model:
            report=run_verifier(value,sources=FakeSources(),model='test')
        self.assertEqual(report['status'],'completed');self.assertEqual(report['output_corrections'],[])
        outgoing=model.call_args_list[1].args[1]['properties']['checks']['items']['anyOf']
        future=next(v for v in outgoing if v['properties']['claim_id']['enum']==['future'])
        self.assertNotIn('supported',future['properties']['status']['enum'])
        self.assertEqual(report['checks'][1]['status'],'unverified');self.assertEqual(report['checks'][1]['claim_kind'],'hypothesis')
        self.assertFalse(report['outreach_authorised'])

    def test_runtime_validation_still_rejects_schema_violating_hypothesis(self):
        value=packet();value['claims'][0]['kind']='hypothesis'
        plan={'action':'finish','query':'','scope':'academic','sector':'other','reason':'Read sources suffice.'}
        with patch('scripts.verify_proposal.structured_response',side_effect=[(plan_reply(plan),{},'test'),(checks(),{},'test'),(checks(),{},'test')]) as model:
            report=run_verifier(value,sources=FakeSources(),model='test')
        self.assertEqual(model.call_count,3);self.assertEqual(report['status'],'incomplete')
        self.assertIsNone(report['checks']);self.assertFalse(report['outreach_authorised'])
        self.assertEqual(len(report['output_corrections']),2)

    def test_canonical_sources_are_reloaded_instead_of_trusting_proposal_quotes(self):
        value=packet();value['proposal']['forged_quote']='External access is guaranteed.'
        report=self.run_mock(value)
        self.assertNotIn('guaranteed',report['sources']['source-A']['text'])

    def test_exhausted_active_budget_cannot_be_reset_by_verifier(self):
        budget=RunBudget(max_models=0)
        with budget_scope(budget),patch('scripts.verify_proposal.structured_response') as model:
            report=run_verifier(packet(),sources=FakeSources(),model='test')
        model.assert_not_called();self.assertEqual(report['status'],'incomplete');self.assertIsNone(report['checks'])
        self.assertFalse(report['outreach_authorised'])

    def test_targeted_search_evidence_is_read_and_bound_to_the_review(self):
        store=FakeSources();store.records['source-B']=dict(store.records['source-A'],id='source-B',text='Further source context.')
        plan={'action':'search_knowledge','query':'missing condition','scope':'academic','sector':'other','reason':'Check context.'}
        with patch.object(store,'search_knowledge',return_value=['source-B'],create=True), \
             patch('scripts.verify_proposal.structured_response',side_effect=[(plan_reply(plan),{},'test'),(checks('unverified',refs=['source-B']),{},'test')]):
            report=run_verifier(packet(),sources=store,model='test')
        self.assertEqual(report['status'],'completed')
        self.assertEqual(set(report['source_hashes']),{'source-A','source-B'})
        store.records['source-B']['text']='Changed contrary evidence.'
        self.assertFalse(verification_is_current(report,packet(),store))

    def test_verifier_cannot_read_an_unregistered_reference(self):
        store=VerificationSources(['project:1:objective'])
        with patch.object(store,'canonical') as reader:
            with self.assertRaises(ValueError):store.read_source(['project:2:objective'])
        reader.assert_not_called()

    def test_invalid_duplicate_source_refs_are_rejected_before_models(self):
        value=packet();value['source_refs']*=2
        with self.assertRaises(ValueError):validate_packet(value)

    def test_selection_verifies_only_the_requested_proposal(self):
        from scripts.coordinator import verify_selected_proposal
        def candidate(pid):
            return {'rationale':'A source-stated plan.','partner_contribution':'Discuss possible work.',
                    'proposed_joint_step':'Confirm data first.','evidence':[{'passage_id':'project:'+pid+':objective'}]}
        run={'intake':{'scientific_task':'Imaging','academic_need':'Comparable work','industry_goal':''},
             'specialists':{'scientific':{'findings':{'recommendations':[candidate('1'),candidate('2')]}}}}
        with patch('scripts.verify_proposal.run_verifier',return_value={'status':'completed'}) as verify:
            verify_selected_proposal(run,'scientific',index=1,proposal_version=2,profile_version=3)
        selected=verify.call_args.args[0]
        self.assertEqual(selected['source_refs'],['project:2:objective'])
        self.assertEqual(selected['proposal_version'],2);self.assertEqual(selected['profile_version'],3)
        self.assertEqual(verify.call_count,1)

    def test_selection_without_a_proposal_fails_before_models(self):
        run={'specialists':{'industry':{'findings':{'opportunities':[]}}}}
        with self.assertRaises(ValueError):packet_from_run(run,'industry')

    def test_discovery_coordinator_does_not_automatically_verify(self):
        from scripts.coordinator import run_coordinator
        with patch('scripts.coordinator.route_request',return_value={'route':'clarification','clarification_questions':['What task?']}), \
             patch('scripts.verify_proposal.run_verifier') as verify:
            result=run_coordinator('Unspecified research')
        verify.assert_not_called();self.assertEqual(result['status'],'clarification')


if __name__=='__main__':unittest.main()
