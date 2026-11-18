import csv
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path

from scripts import enrich_market_profiles as enrich
from scripts.build_market_coparticipation import build as build_links
from tests import test_market_coparticipation as fixtures


class MarketEnrichmentTests(unittest.TestCase):
    def fixture(self, root, country="FI"):
        root = Path(root)
        source, corpus = fixtures.MarketCoparticipationTests().fixture(root)
        with closing(sqlite3.connect(source)) as c:
            c.execute("ALTER TABLE projects ADD COLUMN keywords TEXT DEFAULT 'clinical research'")
            c.execute("UPDATE participations SET country=? WHERE organisation_id='C'",(country,))
            c.commit()
        market = root/'market.db'
        build_links(source,corpus,market,'2026-11-18')
        for archive in ['cordis-horizon.zip','cordis-h2020.zip','cordis-fp7.zip']:
            stream=io.StringIO()
            columns=['organisationID','country','name','projectID','activityType','role','endOfParticipation','organizationURL','contactForm','ecContribution','netEcContribution','totalCost','contentUpdateDate']
            writer=csv.DictWriter(stream,fieldnames=columns,delimiter=';');writer.writeheader()
            if archive=='cordis-horizon.zip':
                for pid in ['A','OLD']:
                    writer.writerow({'organisationID':'C','country':{'GR':'EL','GB':'UK'}.get(country,country),'name':'Company','projectID':pid,'activityType':'PRC','role':'associatedPartner','endOfParticipation':'false','organizationURL':'https://company.example','contactForm':'https://ec.europa.eu/project-contact','ecContribution':'100','contentUpdateDate':'2026-11-01'})
            with zipfile.ZipFile(root/archive,'w') as z:z.writestr('organization.csv',stream.getvalue())
        return source,market

    def test_all_links_are_rechecked_against_source_and_new_date(self):
        with tempfile.TemporaryDirectory() as folder:
            source,market=self.fixture(folder)
            with closing(enrich.connect(market)) as m,closing(enrich.connect(source)) as c:
                self.assertEqual(enrich.audit_links(m,c,'2026-11-18')['invalid_links'],0)
                self.assertEqual(enrich.audit_links(m,c,'2030-01-01')['invalid_links'],2)
            with closing(sqlite3.connect(source)) as c:
                c.execute("UPDATE participations SET ended='true' WHERE organisation_id='C'");c.commit()
            with self.assertRaisesRegex(ValueError,'link audit failed'):
                enrich.build(market,source,folder,Path(folder)/'bad.db')

    def test_abstracts_history_and_source_forms_are_not_promoted_to_investment_or_email(self):
        with tempfile.TemporaryDirectory() as folder:
            source,market=self.fixture(folder);out=Path(folder)/'enriched.db'
            report=enrich.build(market,source,folder,out)
            self.assertEqual(report['candidates_with_source_project_contact_form'],1)
            self.assertEqual(report['reviewed_email_contacts'],0)
            self.assertEqual(report['review_pending_candidates'],1)
            self.assertEqual(report['dense_embeddings_created'],0)
            with closing(sqlite3.connect(out)) as c:
                self.assertEqual(c.execute('SELECT count(*) FROM project_descriptions').fetchone()[0],2)
                profile=json.loads(c.execute('SELECT profile_json FROM entity_profiles').fetchone()[0])
                self.assertEqual(profile['contacts'],[])
                self.assertEqual(profile['investment_mandate'],'not_established')
                self.assertEqual(c.execute("SELECT count(*) FROM market_passages WHERE market_passages MATCH 'clinical'").fetchone()[0],2)
                self.assertIn('not equity investment',c.execute('SELECT finance_json FROM source_observations LIMIT 1').fetchone()[0])
            with self.assertRaises(ValueError):enrich.build(market,source,folder,out)

    def test_reviewed_email_requires_retained_source_and_role(self):
        with tempfile.TemporaryDirectory() as folder:
            source,market=self.fixture(folder);root=Path(folder)
            review={'sources':[{'id':'official','url':'https://company.example/about','observed_at':'2026-11-18','excerpt':'General contact enquiries@company.example','sha256':'a'*64}],
                'profiles':[{'market_id':'cordis:C:FI','identity_note':'Official name match','description':'Research company','remit':'Not established','source_ids':['official'],'description_source_id':'official','remit_source_id':'official','contacts':[{'kind':'email','value':'guessed@company.example','purpose':'Research enquiry','scope':'General team','source_id':'official'}]}]}
            p=root/'review.json';p.write_text(json.dumps(review))
            with self.assertRaisesRegex(ValueError,'not in retained'):
                enrich.build(market,source,folder,root/'bad-email.db',p)
            review['profiles'][0]['contacts'][0]['value']='enquiries@company.example';p.write_text(json.dumps(review))
            report=enrich.build(market,source,folder,root/'valid-email.db',p)
            self.assertEqual(report['reviewed_email_contacts'],1)

    def test_non_web_urls_and_embedded_credentials_are_not_contact_routes(self):
        for value in ['javascript:alert(1)','file:///etc/passwd','https://user:secret@example.org','mailto:a@example.org','']:
            self.assertIsNone(enrich.web_url(value))
        self.assertEqual(enrich.web_url(' https://example.org/contact '),'https://example.org/contact')

    def test_greek_and_uk_source_codes_match_catalogue_countries(self):
        for country in ['GR','GB']:
            with self.subTest(country=country), tempfile.TemporaryDirectory() as folder:
                source,market=self.fixture(folder,country)
                report=enrich.build(market,source,folder,Path(folder)/'enriched.db')
                self.assertEqual(report['candidates_without_raw_observations'],0)
                self.assertEqual(report['candidates_with_source_project_contact_form'],1)
