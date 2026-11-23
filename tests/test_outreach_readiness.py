import copy,json,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import guided_discovery as g,academic_matching as a,revised_discovery as r
from tests import test_guided_market as fixtures

class OutreachReadinessTests(unittest.TestCase):
    def test_usable_route_wins_over_merely_registered_member(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'data').mkdir();entities=[{'entity_id':'u:1','name':'First university','country':'BE','source_names':['FIRST']},{'entity_id':'u:2','name':'Second university','country':'DE','source_names':['SECOND']}]
            (root/'data/academic_contact_entities.json').write_text(json.dumps({'entities':entities}));(root/'data/academic_contact_sources.json').write_text(json.dumps({'sources':[{'entity_id':'u:1','topic_terms':['ancient manuscripts'],'annotations':{'wrong-specialty@example.org':{'role':'Specialist'}},'url':'https://first.example','retrieved_at':'2026-11-22'},{'entity_id':'u:2','annotations':{'research@example.org':{'role':'Research office'}},'url':'https://second.example','retrieved_at':'2026-11-22'}]}))
            portal=object.__new__(g.GuidedDiscoveryPortal);portal.root=root;portal.logos=types.SimpleNamespace(lookup=lambda **kwargs:{})
            p={'project_id':'1','title':'Heat measurement','text':'The consortium studies temperature measurement.','source_url':'https://cordis.europa.eu/project/id/1','source_updated_at':'2026-11-22','start_date':'2020-01-01','end_date':'2035-01-01','participants':[{'name':'FIRST','country':'BE','role':'coordinator'},{'name':'SECOND','country':'DE','role':'participant'}]}
            cards=portal.academic_cards({'abstract':'Heat pump measurements','intent':{'research_summary':'Heat measurements','capability_need':'Sensors'},'mode':'local'},assess=False,retrieved={'passages':[p]})
            self.assertEqual(cards[0]['name'],'Second university');self.assertEqual(cards[0]['email'],'research@example.org');self.assertEqual(cards[0]['institution_role'],'participant');self.assertNotIn('wrong-specialty',[c['value'] for c in cards[0]['contacts']])
    def test_contact_availability_is_evidence_for_routing_not_scientific_capability(self):
        self.assertTrue(a.evidence({'email':'published@example.org'})['public_routing_available']);self.assertFalse(a.evidence({'email':None})['public_routing_available'])
    def test_funding_draft_asks_about_mandate_and_milestones(self):
        helper=fixtures.GuidedMarketTests()
        with tempfile.TemporaryDirectory() as folder:
            root,rows=helper.root(folder);portal=r.RevisedDiscoveryPortal(root,root/'state');intent=helper.intent();prepared={'abstract':'We investigate thermal storage and seek investment.','purpose':'funding','mode':'local','intent':intent,'candidates':g.market.search(intent,root,hybrid=False)};cards,_=portal.market_cards(prepared,assessment=False,limit=1);run=portal.finish(prepared,cards,{},include_academic=False)
            with patch.object(a.api,'structured_response',return_value=({'research_summary':'We investigate thermal storage.'},{},'test')):
                draft=portal.draft({'discovery_id':run['id'],'match_id':cards[0]['id'],'sender':'Demo Researcher','mode':'model'})
            self.assertIn('investment or commercialisation remit',draft['body']);self.assertIn('milestones',draft['body']);self.assertEqual(draft['recipient'],cards[0]['email']);self.assertFalse(draft.get('recipient_approved'))
if __name__=='__main__':unittest.main()
