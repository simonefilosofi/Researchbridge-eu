import json,sqlite3,tempfile,unittest
from pathlib import Path
from scripts.build_market_coparticipation import build,find,partners

class MarketCoparticipationTests(unittest.TestCase):
    def fixture(self,folder):
        source=Path(folder)/'source.db';corpus=Path(folder)/'corpus.db'
        with sqlite3.connect(source) as c:
            c.executescript("CREATE TABLE projects(project_id,title,acronym,programme,start_date,end_date,status,updated_at,source_url,objective); CREATE TABLE participations(project_id,organisation_id,name,country,activity_type,role,ended,ror_id_candidate); CREATE TABLE metadata(key,value); CREATE TABLE institutions(ror_id);")
            for id,start,end in [('A','2025-01-01','2027-12-31'),('OLD','2020-01-01','2021-12-31'),('FUTURE','2027-01-01','2029-12-31'),('ENDED','2025-01-01','2027-12-31'),('SELF','2025-01-01','2027-12-31')]:
                c.execute('INSERT INTO projects VALUES(?,?,?,?,?,?,?,?,?,?)',(id,'Research '+id,id,'horizon_europe',start,end,'SIGNED','2026-11-01','https://cordis.europa.eu/project/id/'+id,'Source objective.'))
            rows=[('A','U','University','DE','HES','coordinator','false',None),('A','R','Research Institute','NL','REC','participant','false',None),('A','C','Company','FI','PRC','associatedPartner','false',None),('A','P','Public body','FI','PUB','participant','false',None),('OLD','H','Historical university','FR','HES','participant','false',None),('OLD','C','Company','FI','PRC','participant','false',None),('FUTURE','U','University','DE','HES','participant','false',None),('FUTURE','C','Company','FI','PRC','participant','false',None),('ENDED','U','University','DE','HES','participant','false',None),('ENDED','D','Ended company','FI','PRC','participant','true',None),('SELF','U','University','DE','HES','participant','false',None),('SELF','U','University','DE','PRC','participant','false',None)]
            c.executemany('INSERT INTO participations VALUES(?,?,?,?,?,?,?,?)',rows);c.execute('INSERT INTO metadata VALUES(?,?)',('built_at','2026-11-16'));c.execute('INSERT INTO institutions VALUES(?)',('ror:1',))
        with sqlite3.connect(corpus) as c:
            c.execute('CREATE TABLE passages(project_id,participants_json)');c.execute('INSERT INTO passages VALUES(?,?)',('A',json.dumps([{'name':'University','country':'DE'}])))
        return source,corpus
    def test_links_include_research_institutes_beyond_expanded_universities_and_keep_roles(self):
        with tempfile.TemporaryDirectory() as folder:
            source,corpus=self.fixture(folder);target=Path(folder)/'out.db';report=build(source,corpus,target,'2026-11-18')
            self.assertEqual(report['project_level_links'],2);self.assertEqual(report['private_cordis_id_country_or_name_candidates'],1)
            result=partners(target,'cordis:R:NL');self.assertEqual(result['candidates'][0]['name'],'Company')
            self.assertIn('associatedPartner',result['candidates'][0]['project_examples'][0]['market_participations_json'])
            self.assertIn('not proof',report['notice'])
    def test_historical_only_academia_are_not_dropped_and_have_no_current_links(self):
        with tempfile.TemporaryDirectory() as folder:
            source,corpus=self.fixture(folder);target=Path(folder)/'out.db';build(source,corpus,target,'2026-11-18')
            row=find(target,'Historical')['academics'][0];self.assertEqual(row['scheduled_project_count'],0);self.assertEqual(row['private_candidates'],0)
    def test_future_ended_public_and_self_pairs_do_not_create_market_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            source,corpus=self.fixture(folder);target=Path(folder)/'out.db';report=build(source,corpus,target,'2026-11-18')
            self.assertEqual(report['shared_scheduled_projects'],1)
            self.assertEqual(partners(target,'cordis:U:DE')['candidates'][0]['shared_projects'],1)
            self.assertEqual(len(partners(target,'cordis:U:DE')['candidates']),1)
    def test_existing_and_source_databases_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            source,corpus=self.fixture(folder)
            with self.assertRaises(ValueError):build(source,corpus,source,'2026-11-18')
            with self.assertRaises(ValueError):build(source,corpus,corpus,'2026-11-18')
            with self.assertRaises(ValueError):find(source,'x',100)
