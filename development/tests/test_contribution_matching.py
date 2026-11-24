import copy,unittest
from unittest.mock import patch
from scripts import contribution_matching as c

QUOTE='The project develops thermal testing methods for heat-pump measurements.'
def source(mid,email=False):return {'id':mid,'description':QUOTE,'public_routing_available':email}
def proposal(mid):return {'id':mid,'requested_contribution':'Compare testing procedures','evidence_index':0,'shared_method_or_input':'Thermal testing','question':'Could this testing method inform our laboratory comparison?','limitation':'Access and transfer need confirmation.'}
def select(ids):return {'request_scope':'requested','decisions':{i:{'strength':2,'reason':'Explicit compatible method.'} for i in ids},'ranked':[proposal(i) for i in ids]}
def verify(ids,best='',equivalent=()):return {'checks':{i:{'accept':bool(best),'activity_supported':True,'input_compatible':True,'material_gap':False,'contribution_type':'complementary','compatibility_evidence_index':0,'compatibility_explanation':'Both methods compare thermal measurements under controlled conditions.','evidence_index':0,'question':proposal(i)['question'],'reason':'Supports a potential methods discussion.'} for i in ids},'best_id':best,'equivalent_ids':list(equivalent)}

class ContributionTests(unittest.TestCase):
    def test_every_addressable_span_preserves_original_text(self):
        text='First short sentence.  The original measurement method uses carefully calibrated sensors.\nA second method follows.'
        self.assertTrue(c.source_spans(text));self.assertTrue(all(s in text for s in c.source_spans(text)))
        self.assertEqual(c.span_at(c.source_spans(text),999),'');self.assertEqual(c.span_at(c.source_spans(text),True),'')
    def run_assess(self,sources,answers):
        with patch.object(c.api,'structured_response',side_effect=[(a,{},'test') for a in answers]) as api:
            result,trace=c.assess('Need thermal testing',sources,'academic')
        return result,trace,api
    def test_recovery_reviews_remaining_sources_only_once(self):
        ids=['a','b','c','d'];result,trace,api=self.run_assess([source(i) for i in ids],[select(ids),verify(ids[:3]),verify(['d'],'d')])
        self.assertEqual(result[0]['id'],'d');self.assertTrue(trace['recovery_used']);self.assertEqual(api.call_count,3)
    def test_contact_tie_break_requires_independent_equivalence(self):
        ids=['a','b'];sources=[source('a'),source('b',True)]
        for equivalents,expected in [([], 'a'),(['a','b'],'b')]:
            result,trace,api=self.run_assess(sources,[select(ids),verify(ids,'a',equivalents)])
            self.assertEqual(result[0]['id'],expected)
    def test_contact_does_not_rescue_rejected_evidence(self):
        ids=['a','b'];review=verify(ids,'a',['a','b']);review['checks']['b']['accept']=False
        result,_,_=self.run_assess([source('a'),source('b',True)],[select(ids),review]);self.assertEqual(result[0]['id'],'a')
    def test_invented_quote_never_becomes_a_proposal(self):
        answer=select(['a']);answer['ranked'][0]['evidence_index']=999
        review=verify(['a'],'a');review['checks']['a']['evidence_index']=999
        result,_,api=self.run_assess([source('a')],[answer,review]);self.assertEqual(result,[]);self.assertEqual(api.call_count,2)
    def test_verifier_cannot_publish_an_invented_quote(self):
        review=verify(['a'],'a');review['checks']['a']['evidence_index']=999
        result,_,_=self.run_assess([source('a')],[select(['a']),review]);self.assertEqual(result,[])
    def test_invalid_best_quote_keeps_other_verified_literal_candidate(self):
        ids=['a','b'];review=verify(ids,'a');review['checks']['a']['evidence_index']=999
        result,trace,api=self.run_assess([source('a'),source('b')],[select(ids),review])
        self.assertEqual(result[0]['id'],'b');self.assertEqual(api.call_count,2);self.assertTrue(trace['publication_recovery'])
    def test_incompatible_or_topic_only_accepted_proposal_is_blocked(self):
        for key,value in [('activity_supported',False),('input_compatible',False),('material_gap',True),('contribution_type','topic_only'),('compatibility_evidence_index',999),('compatibility_explanation','')]:
            with self.subTest(key=key):
                review=verify(['a'],'a');review['checks']['a'][key]=value
                result,_,_=self.run_assess([source('a')],[select(['a']),review])
                self.assertEqual(result,[])
    def test_optional_branch_rejects_only_complementary_overlap(self):
        answer=select(['a']);answer['request_scope']='optional'
        with patch.object(c.api,'structured_response',return_value=(answer,{},'test')) as api:
            result,_=c.assess('Thermal testing',[source('a')],'academic',request_context='An academic introduction is optional.')
            self.assertEqual(result,[]);self.assertEqual(api.call_count,1)
    def test_optional_branch_requires_independently_verified_direct_fit(self):
        answer=select(['a']);answer['request_scope']='optional';answer['decisions']['a']['strength']=3
        for kind,expected in [('complementary',False),('direct',True)]:
            review=verify(['a'],'a');review['checks']['a']['contribution_type']=kind
            with patch.object(c.api,'structured_response',side_effect=[(answer,{},'test'),(review,{},'test')]):
                result,_=c.assess('Thermal testing',[source('a')],'academic',request_context='Academic lead optional.')
                self.assertEqual(bool(result),expected)
    def test_unrequested_branch_does_not_add_a_lead(self):
        answer=select(['a']);answer['request_scope']='not_requested'
        with patch.object(c.api,'structured_response',return_value=(answer,{},'test')) as api:
            result,_=c.assess('Need',[source('a')],'academic',request_context='Only a company please.')
            self.assertEqual(result,[]);self.assertEqual(api.call_count,1)
    def test_duplicate_proposal_keeps_first_and_reviews_distinct_sources_once(self):
        answer=select(['a','b']);duplicate=dict(proposal('a'),requested_contribution='Discard this alternative contribution')
        answer['ranked'].insert(1,duplicate)
        result,trace,api=self.run_assess([source('a'),source('b')],[answer,verify(['a','b'],'a')])
        self.assertEqual(result[0]['requested_contribution'],'Compare testing procedures')
        self.assertEqual(trace['discarded_duplicate_proposals'],[{'id':'a','position':1}])
        reviewed=__import__('json').loads(api.call_args_list[1].args[0][1]['content'])['proposals']
        self.assertEqual([p['proposal']['id'] for p in reviewed],['a','b']);self.assertEqual(api.call_count,2)
    def test_duplicate_does_not_rescue_a_rejected_proposal(self):
        answer=select(['a']);answer['ranked']*=2
        result,trace,api=self.run_assess([source('a')],[answer,verify(['a'])])
        self.assertEqual(result,[]);self.assertEqual(api.call_count,2)
        self.assertEqual(trace['discarded_duplicate_proposals'],[{'id':'a','position':1}])
    def test_unknown_ranked_id_still_fails_before_verification(self):
        answer=select(['a']);answer['ranked']+=[proposal('a'),proposal('unknown')]
        with patch.object(c.api,'structured_response',return_value=(answer,{},'test')) as api:
            with self.assertRaisesRegex(ValueError,'Unknown contribution proposal'):c.assess('Need',[source('a')],'academic')
            self.assertEqual(api.call_count,1)
    def test_two_recorded_duplicate_failures_reach_verification_without_paid_calls(self):
        import gzip,json
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]
        entries=[json.loads(line) for line in gzip.decompress((root/'data/branch_pilot/evidence.jsonl.gz').read_bytes()).decode().splitlines()]
        records={e['path']:e['data'] for e in entries};checked=[]
        for index in ('00009','00030'):
            request=records['requests/'+index+'.json']['payload'];data=json.loads(request['input'][1]['content'])
            response=records['responses/'+index+'.json']
            text=''.join(c.get('text','') for msg in response['output'] for c in msg.get('content',[]) if c.get('type')=='output_text')
            answer=json.loads(text);ids=[p['id'] for p in answer['ranked']]
            self.assertGreater(len(ids),len(set(ids)))
            cid='F01' if index=='00009' else 'F03'
            pool=json.loads((root/'data/branch_pilot/pools'/(cid+'.json')).read_text());sources=[x for x in pool['sources'] if x['id'] in answer['decisions']]
            calls=[]
            def offline(messages,*args,**kwargs):
                payload=json.loads(messages[1]['content']);calls.append(payload)
                if len(calls)==1:return copy.deepcopy(answer),{},'retained-selector'
                keys=[p['proposal']['id'] for p in payload['proposals']]
                self.assertEqual(len(keys),len(set(keys)))
                return verify(keys),{},'offline-reject-all'
            with patch.object(c.api,'structured_response',side_effect=offline):
                result,trace=c.assess(data['need'],sources,data['source_kind'],request_context=data['user_request'])
            self.assertEqual(result,[]);self.assertTrue(trace['discarded_duplicate_proposals']);self.assertGreater(len(calls),1)
            checked.append(cid)
        self.assertEqual(checked,['F01','F03'])
    def test_verifier_cannot_rerank_accepted_sources_over_selector(self):
        ids=['a','b'];result,trace,_=self.run_assess([source('a'),source('b',True)],[select(ids),verify(ids,'b',['b'])])
        self.assertEqual(result[0]['id'],'a')
    def test_market_optional_method_gap_does_not_reject_documented_workflow(self):
        for gap,expected in [(False,True),(True,False)]:
            review=verify(['a'],'a');review['checks']['a']['input_compatible']=False;review['checks']['a']['material_gap']=gap
            with patch.object(c.api,'structured_response',side_effect=[(select(['a']),{},'test'),(review,{},'test')]):
                result,_=c.assess('Documented operational workflow',[source('a')],'market')
            self.assertEqual(bool(result),expected)
            if result:self.assertFalse(result[0]['input_compatible']);self.assertIn('unverified',result[0]['limitation'])
    def test_duplicate_candidates_are_rejected_before_spending(self):
        with patch.object(c.api,'structured_response') as api:
            with self.assertRaises(ValueError):c.assess('Need',[source('a'),source('a')],'academic')
            api.assert_not_called()
    def test_missing_decision_is_rejected(self):
        answer=select(['a']);answer['decisions']={}
        with self.assertRaises(ValueError):self.run_assess([source('a')],[answer])
    def test_market_hard_constraints_precede_model(self):
        intent={'countries':['DE'],'excluded_countries':[],'purpose':'funding'}
        candidates=[{'entity':{'market_id':'x','country':'FR','entity_type':'investor','contacts':[]}}, {'entity':{'market_id':'y','country':'DE','entity_type':'company','contacts':[]}}]
        with patch.object(c.api,'structured_response') as api:
            result,trace=c.market_assess(intent,candidates)
            self.assertEqual(result,[]);api.assert_not_called()

if __name__=='__main__':unittest.main()
