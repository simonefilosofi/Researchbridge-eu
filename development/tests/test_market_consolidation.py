import gzip,json,sqlite3,tempfile,unittest
from pathlib import Path
from scripts.consolidate_market_research import consolidate

class MarketConsolidationTests(unittest.TestCase):
    def fixture(self,folder,status='batched_search_attempted_leads_unverified'):
        r=Path(folder);market=r/'market.db'
        with sqlite3.connect(market) as c:
            c.executescript('CREATE TABLE market_candidates(id,name,country); CREATE TABLE links(market_id,project_id);')
            c.execute("INSERT INTO market_candidates VALUES('cordis:A:DE','Acme GmbH','DE')");c.execute("INSERT INTO links VALUES('cordis:A:DE','P')")
        for name in ['source.db','discovered.db']:
            with sqlite3.connect(r/name) as c:c.execute('CREATE TABLE observations(observation_json)')
        d=r/'discovery';d.mkdir();(d/'search_one.json').write_text(json.dumps([{'market_id':'cordis:A:DE','query':'Acme GmbH DE contact','attempted_at':'2026-11-18','status':status,'results':[]}]))
        (r/'reviews.json').write_text('{"profiles":[]}');(r/'jobs.json').write_text('[{"market_ids":["cordis:A:DE"]}]')
        return [market,r/'source.db',r/'discovered.db',d,r/'reviews.json',r/'jobs.json',r/'out']
    def test_rate_limited_record_cannot_count_as_completed_search(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder,'search_service_error')
            with self.assertRaisesRegex(ValueError,'still needs'):consolidate(*args)
    def test_searched_record_without_public_email_stays_missing_and_unapproved(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder);result=consolidate(*args)
            self.assertEqual(result['remaining_records_named_search_attempted'],1)
            self.assertEqual(result['records_without_public_email_leads'],1)
            self.assertEqual(result['candidates_with_description_leads'],0)
            self.assertEqual(result['automatic_recommendation_ready_profiles_added'],0)
    def test_extracted_contact_keeps_source_and_pending_identity_without_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder)
            observation={'market_id':'cordis:A:DE','url':'https://acme.eu/','observed_at':'2026-11-18','description':'Acme develops equipment.','description_kind':'website_meta_description_self_report','emails':[{'email':'info@acme.eu','context':'General contact'}]}
            for path in args[1:3]:
                with sqlite3.connect(path) as c:c.execute('INSERT INTO observations VALUES(?)',(json.dumps(observation),))
            result=consolidate(*args)
            self.assertEqual(result['candidates_with_public_email_leads'],1)
            with gzip.open(args[-1]/'enrichment_queue_v2.jsonl.gz','rt') as f:row=json.loads(next(f))
            self.assertFalse(row['recipient_approved'])
            self.assertEqual(row['research_status'],'website_evidence_identity_and_role_review_pending')
            self.assertEqual(len(row['description_leads']),1)
            self.assertEqual(row['public_email_leads'][0]['sources'][0]['url'],observation['url'])
