import json,tempfile,unittest
from pathlib import Path
from scripts import plan_market_discovery_fetch as discovery

class MarketDiscoveryTests(unittest.TestCase):
    def fixture(self,root,records):
        p=Path(root);(p/'discovery').mkdir();(p/'discovery/search_test.json').write_text(json.dumps(records));old=p/'old.json';old.write_text('[]');return old
    def record(self,id,name,results):
        return {'market_id':id,'name':name,'country':'DE','query':name+' contact','attempted_at':'2026-11-18','results':results}
    def test_shared_domain_preserves_separate_entities_and_unverified_origin(self):
        with tempfile.TemporaryDirectory() as folder:
            results=[{'title':'Acme official site','url':'https://acme.eu/'}]
            old=self.fixture(folder,[self.record('cordis:A:DE','Acme GmbH',results),self.record('cordis:B:FR','Acme SAS',results)])
            jobs=discovery.plan(folder,old)
            self.assertEqual(len(jobs),1);self.assertEqual(jobs[0]['market_ids'],['cordis:A:DE','cordis:B:FR'])
            self.assertEqual(jobs[0]['kind'],'named_search_site_identity_pending')
    def test_directories_unsafe_urls_and_unrelated_hosts_are_not_official_site_jobs(self):
        with tempfile.TemporaryDirectory() as folder:
            results=[{'title':'Acme','url':u} for u in ['http://127.0.0.1/','https://linkedin.com/company/acme/','https://other.eu/acme','https://acme.eu/brochure.pdf']]
            old=self.fixture(folder,[self.record('cordis:A:DE','Acme GmbH',results)])
            self.assertEqual(discovery.plan(folder,old),[])
    def test_equal_scoring_duplicate_leads_do_not_compare_dictionaries(self):
        with tempfile.TemporaryDirectory() as folder:
            results=[{'title':'Acme official company','url':'https://acme.eu/'}]*2
            old=self.fixture(folder,[self.record('cordis:A:DE','Acme GmbH',results)])
            self.assertEqual(len(discovery.plan(folder,old)),1)
