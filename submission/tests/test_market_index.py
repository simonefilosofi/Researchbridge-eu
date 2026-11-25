"""Evidence-scope and provenance checks for the separate expanded catalogue."""
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import market_index as market
from tests import test_discovery_portal

class ExpandedMarketTests(unittest.TestCase):
    def observation(self,root,html,url='https://acme.eu/about'):
        raw=html.encode();(root/'page.html').write_bytes(raw)
        return {'url':url,'archive_path':'page.html','sha256':hashlib.sha256(raw).hexdigest(),'observed_at':'2026-11-21','emails':[]}
    def fixture_index(self,root):
        data=root/'data/market';data.mkdir(parents=True)
        sources={'project':{'id':'project','url':'https://cordis.europa.eu/project/id/1','observed_at':'2026-11-18','title':'Industrial heat pump monitoring','excerpt':'A consortium develops industrial heat pump monitoring sensors.'}}
        base={'market_id':'cordis:1:DE','display_name':'Acme','country':'DE','entity_type':'organisation','description':'Documented consortium participation; specific organisational capabilities are unverified.','description_source_id':'project','description_source_url':sources['project']['url'],'source_ids':['project'],'evidence_level':'project_participation_only','identity_note':'Identity needs confirmation','review_gaps':['Capabilities unverified'],'contacts':[{'kind':'official_page','value':sources['project']['url'],'source_id':'project','scope':'Consortium page only','purpose':'Further research'}],'project_links':[{'source_id':'project','source_url':sources['project']['url'],'title':'Heat pumps','academic_participants':[],'scheduled_current':True}]}
        report={'searchable_organisations':1,'sources':1,'project_passages':1,'evidence_levels':{'project_participation_only':1},'organisation_descriptions':0}
        passages=[(base['market_id'],'project','project_participation',sources['project']['excerpt'])]
        market.write_gzip(data/'expanded_matching_entities.jsonl.gz',[base]);market.write_gzip(data/'expanded_matching_sources.jsonl.gz',sources.values());market.write_gzip(data/'expanded_matching_passages.jsonl.gz',[{'market_id':p[0],'source_id':p[1],'kind':p[2],'text':p[3]} for p in passages]);(data/'expanded_matching_snapshot.json').write_text(json.dumps(report))
        return base,report
    def test_portable_restore_retrieval_and_funding_abstention(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);entity,report=self.fixture_index(root);db=root/'runtime'/market.DB_NAME
            market.restore(root,db);hits=market.search(db,'industrial heat pump monitoring')
            self.assertEqual(len(hits),1);self.assertIn('not organisation-specific capability',hits[0]['entity']['description'])
            self.assertEqual(market.search(db,'industrial heat pump monitoring',purpose='funding'),[])
            self.assertEqual(market.search(db,'nonexistenttoken'),[])
            self.assertEqual(market.summary(db)['recommendable_organisations'],0)
            self.assertEqual(market.search(db,'industrial heat pump monitoring',require_contact=True),[])
            sources=list(market.read_gzip(root/'data/market/expanded_matching_sources.jsonl.gz'));sources[0]['id']='missing'
            market.write_gzip(root/'data/market/expanded_matching_sources.jsonl.gz',sources)
            with self.assertRaisesRegex(ValueError,'Missing expanded'):market.restore(root,db)
    def test_description_and_sourced_email_are_both_required(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);base,report=self.fixture_index(root)
            self.assertFalse(market.recommendation_eligible(base))
            base['evidence_level']='automatically_source_checked_description'
            self.assertFalse(market.recommendation_eligible(base))
            base['contacts']=[{'kind':'email','value':'info@acme.eu','source_id':'project'}]
            self.assertTrue(market.recommendation_eligible(base))
            data=root/'data/market';market.write_gzip(data/'expanded_matching_entities.jsonl.gz',[base]);market.restore(root)
            self.assertEqual(len(market.search(root/'runtime'/market.DB_NAME,'industrial heat pump',require_contact=True)),1)
            self.assertEqual(market.summary(root/'runtime'/market.DB_NAME)['recommendable_organisations'],1)

    def test_project_only_records_are_not_suggested(self):
        with tempfile.TemporaryDirectory() as folder:
            portal,academic,item=test_discovery_portal.PortalTests().fixture(folder)
            root=Path(folder);(root/'data/market').rename(root/'data/legacy-market')
            entity,report=self.fixture_index(root);market.restore(root)
            def answer(messages,schema,*args,**kwargs):
                ids=schema['properties']['matches']['items']['properties']['id']['enum']
                return {'matches':[{'id':ids[0],'fit':'promising','reason':'Shared project topic; role needs confirmation.','next_step':'Ask about actual role.','gaps':['Role unverified']}]},{},'test'
            with patch('scripts.discovery_portal.rag_pilot.retrieve',return_value=academic),patch('scripts.discovery_portal.openai_client.load_environment',return_value={'key_configured':True,'generation_model':'test'}),patch('scripts.discovery_portal.openai_client.structured_response',side_effect=answer):
                run=portal.discover({'abstract':'Industrial heat pump monitoring and sensor validation for maintenance.','mode':'live'})
            self.assertFalse(any(m['kind']=='market' for m in run['matches']))


if __name__=='__main__':unittest.main()
