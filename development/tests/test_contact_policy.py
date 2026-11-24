import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import revised_discovery as r
from tests import test_guided_market as fixtures

class ContactPolicyTests(unittest.TestCase):
    def card(self,mid,email):
        return {'id':mid,'kind':'academic','email':email,'contacts':[{'kind':'email','value':email,'source_url':'https://university.example/research'}] if email else []}
    def test_route_requires_valid_email_exact_binding_and_source(self):
        good=self.card('a','research@example.org');self.assertTrue(r.has_published_email(good))
        for mutate in [lambda c:c.update(email=None),lambda c:c.update(email='invented@example.org'),lambda c:c['contacts'][0].update(source_url=''),lambda c:c['contacts'][0].update(source_url='javascript:alert(1)'),lambda c:c.update(email='research@example.org\r\nBcc:bad@example.org')]:
            card=copy.deepcopy(good);mutate(card);self.assertFalse(r.has_published_email(card))
    def run_academic(self,policy,cards):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=fixtures.GuidedMarketTests().root(folder);portal=r.RevisedDiscoveryPortal(root,root/'state');prepared={'abstract':'Thermal testing','mode':'live','contact_policy':policy,'intent':{'academic_need':'Thermal methods'}}
            with patch.object(r.academic,'retrieve',return_value={'passages':[]}),patch.object(r.base.GuidedDiscoveryPortal,'academic_cards',return_value=cards),patch.object(r.academic,'assess',return_value=([],{})) as assess:
                result=portal.academic_cards(prepared);seen=assess.call_args.args[1]
            return result,seen,portal.academic_contact_trace
    def test_filter_precedes_assessment_and_preserves_candidate_order(self):
        cards=[self.card('unreachable',None),self.card('contactable','research@example.org'),self.card('another','other@example.org')];out,seen,trace=self.run_academic('outreach_ready',cards)
        self.assertEqual([c['id'] for c in seen],['contactable','another']);self.assertEqual(trace['excluded_without_published_email'],['unreachable']);self.assertEqual(trace['retrieved_candidates'],3)
    def test_research_leads_keeps_unreachable_candidates(self):
        cards=[self.card('lead',None),self.card('contact','research@example.org')];out,seen,trace=self.run_academic('research_leads',cards);self.assertEqual(seen,cards);self.assertEqual(trace['excluded_without_published_email'],[])
    def test_contactable_but_rejected_candidates_do_not_become_matches(self):
        out,seen,trace=self.run_academic('outreach_ready',[self.card('contact','research@example.org')]);self.assertEqual(out,[]);self.assertEqual(len(seen),1)
    def test_empty_eligible_pool_does_not_fall_back_to_unreachable(self):
        out,seen,trace=self.run_academic('outreach_ready',[self.card('lead',None)]);self.assertEqual(out,[]);self.assertEqual(seen,[]);self.assertEqual(trace['eligible_candidates'],0)
    def test_gap_is_visible_and_trace_does_not_leak(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=fixtures.GuidedMarketTests().root(folder);portal=r.RevisedDiscoveryPortal(root,root/'state');prepared={'abstract':'Thermal measurements','mode':'local','purpose':'collaboration','contact_policy':'outreach_ready','intent':fixtures.GuidedMarketTests().intent(),'candidates':[]}
            with patch.object(portal,'academic_cards',return_value=[]):run=portal.finish(prepared,[],{},include_academic=True)
            self.assertEqual(run['component_status']['academic'],'no_supported_contactable_match');self.assertIn('published email',run['notice']);self.assertEqual(run['academic_contact_filter'],{})
    def test_bad_policy_fails_before_planning(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=fixtures.GuidedMarketTests().root(folder);portal=r.RevisedDiscoveryPortal(root,root/'state')
            with patch.object(r.academic,'plan') as planner:
                with self.assertRaises(ValueError):portal.prepare({'abstract':'Thermal measurements','mode':'local','contact_policy':'guess_private_emails'})
                planner.assert_not_called()
if __name__=='__main__':unittest.main()
