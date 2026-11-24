import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import academic_matching as a,revised_discovery as r
from tests import test_guided_market as fixtures

class AcademicMatchingTests(unittest.TestCase):
    def card(self):
        return {'id':'academic:1','project_id':'1','kind':'academic','name':'Example University','institution_role':'participant','title':'Thermal methods','description':'The project will develop thermal storage measurement and modelling methods for industrial heat recovery.','source_url':'https://cordis.europa.eu/project/id/1','project_dates':'2026-2030','participants':[{'name':'Example University','role':'participant'}],'email':'research@example.eu','contacts':[{'kind':'email','value':'research@example.eu','source_url':'https://example.eu/contact','scope':'Institutional routing only'}],'gaps':[]}
    def test_missing_or_rewritten_quote_cannot_publish(self):
        c=self.card();answer={'decisions':{c['id']:{'strength':2,'quote':'The university owns a fully operational thermal storage facility.'}},'primary_id':c['id']}
        with patch.object(a.api,'structured_response',return_value=(answer,{},'test')):cards,trace=a.assess('Thermal measurement', [c],verify=False)
        self.assertEqual(cards,[])
    def test_literal_quote_and_member_role_are_kept_without_free_capability_claim(self):
        c=self.card();answer={'decisions':{c['id']:{'strength':2,'quote':c['description']}},'primary_id':c['id']};review={'checks':{c['id']:{'accept':True,'quote':c['description'],'reason':'Relevant objective method.'}},'best_id':c['id']}
        with patch.object(a.api,'structured_response',side_effect=[(answer,{},'test'),(review,{},'test')]):cards,trace=a.assess('Thermal measurement',[c])
        self.assertEqual(cards[0]['evidence_quote'],c['description']);self.assertIn('listed as participant',cards[0]['reason']);self.assertIn('individual contribution and access need confirmation',cards[0]['reason'])
    def test_verifier_can_reject_broad_overlap(self):
        c=self.card();answer={'decisions':{c['id']:{'strength':2,'quote':c['description']}},'primary_id':c['id']};review={'checks':{c['id']:{'accept':False,'quote':'','reason':'Wrong scientific application.'}},'best_id':''}
        with patch.object(a.api,'structured_response',side_effect=[(answer,{},'test'),(review,{},'test')]):cards,trace=a.assess('RNA extraction',[c])
        self.assertEqual(cards,[])
    def test_hybrid_uses_scientific_queries_and_deduplicates_projects(self):
        project={'project_id':'1','text':'Research objective'};calls=[]
        def retrieve(query,method,*args,**kwargs):calls.append((query,method));return {'passages':[project]}
        with patch.object(a.rag_pilot,'retrieve',side_effect=retrieve):result=a.retrieve({'academic_queries':['thermal measurement','storage modelling'],'queries':['investor funding']},Path('/tmp'),'hybrid')
        self.assertEqual(len(result['passages']),1);self.assertEqual(len(calls),4);self.assertFalse(any('funding' in q for q,m in calls))
    def test_draft_contains_only_sourced_recipient_facts_and_neutral_questions(self):
        helper=fixtures.GuidedMarketTests()
        with tempfile.TemporaryDirectory() as folder:
            root,rows=helper.root(folder);p=r.RevisedDiscoveryPortal(root,root/'state');c=self.card();c['evidence_quote']=c['description']
            prepared={'abstract':'We investigate thermal measurement.','mode':'local','purpose':'collaboration','intent':helper.intent(),'candidates':[]}
            run=p.finish(prepared,[c],{},include_academic=False)
            with patch.object(a.api,'structured_response',return_value=({'sentence_indices':[0]},{},'test')) as writer:
                draft=p.draft({'discovery_id':run['id'],'match_id':c['id'],'sender':'Demo Researcher','mode':'model'})
            self.assertEqual(json.loads(writer.call_args.args[0][1]['content']),{'research_sentences':[{'index':0,'text':prepared['abstract']}]});self.assertIn('lists Example University as participant',draft['body']);self.assertIn('project-level description',draft['body']);self.assertEqual(draft['recipient'],c['email']);self.assertNotIn('your effort',draft['body']);self.assertEqual(draft['research_quotes'],[prepared['abstract']])
            self.assertFalse(draft.get('recipient_approved'))

    def test_partial_candidate_requires_independent_acceptance(self):
        c=self.card();answer={'decisions':{c['id']:{'strength':1,'quote':c['description']}},'primary_id':''};review={'checks':{c['id']:{'accept':True,'quote':c['description'],'reason':'A compatible sub-method can inform this question.'}},'best_id':c['id']}
        with patch.object(a.api,'structured_response',side_effect=[(answer,{},'test'),(review,{},'test')]):cards,trace=a.assess('Complementary thermal measurement method',[c])
        self.assertEqual(len(cards),1);self.assertTrue(trace['verification']['checks'][c['id']]['accept'])
        answer['primary_id']=c['id']
        with patch.object(a.api,'structured_response',return_value=(answer,{},'test')):cards,trace=a.assess('Complementary thermal method',[c],verify=False)
        self.assertEqual(cards,[])
    def test_clarification_result_does_not_reuse_previous_academic_trace(self):
        helper=fixtures.GuidedMarketTests()
        with tempfile.TemporaryDirectory() as folder:
            root,rows=helper.root(folder);p=r.RevisedDiscoveryPortal(root,root/'state');intent=helper.intent();intent.update(clarify=True,question='What scientific topic should we investigate?')
            p.academic_trace={'previous_project':'unrelated old context'}
            run=p.finish({'abstract':'Research not specified.','mode':'local','purpose':'validation','intent':intent,'candidates':[]},[],{},include_academic=True)
            self.assertEqual(run['academic_trace'],{})

if __name__=='__main__':unittest.main()
