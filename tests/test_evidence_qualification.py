import copy,unittest
from unittest.mock import Mock
from scripts import evidence_qualification as q,scientific_agent,verify_proposal,expanded_runtime

class EvidenceQualificationTests(unittest.TestCase):
    def schema(self):
        item=copy.deepcopy(verify_proposal.CHECK);item['properties']['evidence_ids']['items']['enum']=['source']
        return {'type':'object','properties':{'checks':{'type':'array','items':item}}}
    def check(self,status,part):
        return {'claim_id':'c','status':status,'evidence_ids':['source'],'reason':'Assess the complete claim.','remaining_checks':[],
            'material_parts':[{'text':'Attribute','status':part,'evidence_ids':['source'] if part!='unverified' else [],'reason':'Evidence comparison.'}]}
    def test_mixed_claim_cannot_be_supported_if_material_attribute_missing(self):
        delegate=Mock(return_value=({'checks':[self.check('supported','unverified')]},{},'model'))
        result,_,_=q.verification_response(delegate)([],self.schema(),'model')
        self.assertEqual(result['checks'][0]['status'],'unverified');self.assertTrue(result['checks'][0]['remaining_checks'])
        self.assertEqual(result['checks'][0]['model_status_before_control'],'supported')
    def test_silence_is_not_contradiction(self):
        delegate=Mock(return_value=({'checks':[self.check('contradicted','unverified')]},{},'model'))
        self.assertEqual(q.verification_response(delegate)([],self.schema(),'model')[0]['checks'][0]['status'],'unverified')
    def test_explicit_contradiction_and_fully_supported_claim_are_preserved(self):
        for status in ('supported','contradicted'):
            delegate=Mock(return_value=({'checks':[self.check(status,status)]},{},'model'))
            self.assertEqual(q.verification_response(delegate)([],self.schema(),'model')[0]['checks'][0]['status'],status)
    def test_material_part_cannot_cite_unread_source(self):
        check=self.check('supported','supported');check['material_parts'][0]['evidence_ids']=['invented']
        delegate=Mock(return_value=({'checks':[check]},{},'model'))
        with self.assertRaises(ValueError):q.verification_response(delegate)([],self.schema(),'model')
    def test_missing_attribute_is_visible_and_cross_project_citations_are_denied(self):
        context=[{'id':'source','project_id':'1','text':'We plan membrane preparation.','source_url':'https://example.org','source_updated_at':'2026-11-18'}]
        checks=[{'requested_attribute':'durability','source_status':'not_established','sentence_ids':[],'note':'No lifetime testing is described.'}]
        selection={'recommendations':[{'project_id':'1','attribute_checks':checks}]}
        delegate=Mock(return_value={'recommendations':[{'unknowns':[]}]})
        result=q.attach_proposals(delegate)(selection,context)
        self.assertIn('durability',result['recommendations'][0]['unknowns'][0])
        selection['recommendations'][0]['attribute_checks'][0].update(source_status='source_stated',sentence_ids=['other:sentence:0'])
        with self.assertRaises(ValueError):q.attach_proposals(delegate)(selection,context)
    def test_expanded_schemas_and_prompts_restore(self):
        original=(scientific_agent.FINDINGS_SCHEMA,scientific_agent.attach_proposals,verify_proposal.structured_response,verify_proposal.FINAL_PROMPT)
        with expanded_runtime.activate('expanded'):
            self.assertIn('attribute_checks',scientific_agent.FINDINGS_SCHEMA['properties']['recommendations']['items']['properties'])
            self.assertIn('material_parts',verify_proposal.FINAL_PROMPT)
        self.assertEqual(original,(scientific_agent.FINDINGS_SCHEMA,scientific_agent.attach_proposals,verify_proposal.structured_response,verify_proposal.FINAL_PROMPT))
