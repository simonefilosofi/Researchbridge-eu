import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import collect_market_web_evidence as web


class MarketWebEvidenceTests(unittest.TestCase):
    def page(self,html):
        page=web.Page();page.feed(html);return page

    def test_hidden_text_privacy_press_and_image_addresses_are_excluded(self):
        page=self.page('<title>ACME</title><script>secret@acme.eu</script><p>General enquiries info@acme.eu</p><p>privacy@acme.eu dataprotectionofficer@acme.eu image@2x.png</p>')
        data=web.extract(page,'https://acme.eu/')
        self.assertEqual([x['email'] for x in data['emails']],['info@acme.eu'])
        self.assertEqual(len(data['excluded_emails']),3)
        data=web.extract(self.page('<title>Press contacts</title><p>Jane Smith jane.smith@acme.eu</p>'),'https://acme.eu/newsroom/contact')
        self.assertEqual(data['emails'],[])

    def test_placeholder_description_is_rejected_and_visible_paragraph_is_labelled(self):
        paragraph='ACME develops specialist equipment for renewable energy research and provides engineering services to industrial customers across several technical applications.'
        page=self.page('<meta name="description" content="Use this space to add a brief description of your project."><p>'+paragraph+'</p>')
        result=web.extract(page)
        self.assertEqual(result['description'],paragraph)
        self.assertEqual(result['description_kind'],'website_visible_paragraph_unreviewed')

    def test_non_public_literal_urls_credentials_ports_and_cross_site_followups_are_rejected(self):
        for url in ['http://127.0.0.1/','http://[::1]/','http://localhost/','http://service.internal/','https://user:password@acme.eu/','https://acme.eu:8080/','file:///etc/passwd']:
            self.assertIsNone(web.public_url(url),url)
        self.assertTrue(web.same_site('https://www.acme.eu/contact','https://acme.eu/'))
        self.assertFalse(web.same_site('https://attacker.eu/contact','https://acme.eu/'))
        self.assertFalse(web.same_site('https://acme.eu.attacker.eu/contact','https://acme.eu/'))

    def test_redirect_planning_does_not_require_downloaded_body_or_follow_other_hosts(self):
        with tempfile.TemporaryDirectory() as folder:
            raw=Path(folder)/'raw';raw.mkdir()
            j=web.job('https://acme.eu/','source_listed_site',['cordis:1:DE'])
            p=raw/(j['id']+'.json')
            p.write_text(json.dumps({'http_code':301,'exitcode':47,'redirect_url':'https://www.acme.eu/en/'}))
            planned=web.follow_jobs(folder,[j]);self.assertEqual(len(planned),1)
            self.assertEqual(planned[0]['market_ids'],j['market_ids'])
            p.write_text(json.dumps({'http_code':301,'exitcode':47,'redirect_url':'http://127.0.0.1/'}))
            self.assertEqual(web.follow_jobs(folder,[j]),[])

    def test_compilation_keeps_unreviewed_status_and_provenance(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);raw=root/'raw';raw.mkdir();source=root/'source.db'
            with sqlite3.connect(source) as c:
                c.execute('CREATE TABLE market_candidates(id)');c.execute("INSERT INTO market_candidates VALUES('cordis:1:DE')")
            j=web.job('https://acme.eu/','source_listed_site',['cordis:1:DE'])
            (raw/(j['id']+'.html')).write_text('<title>ACME</title><meta name="description" content="ACME develops renewable energy equipment and supplies technical research services."><p>General contact info@acme.eu</p>')
            (raw/(j['id']+'.json')).write_text(json.dumps({'http_code':200,'exitcode':0,'content_type':'text/html','url_effective':j['url']}))
            out=root/'evidence.db';report=web.compile_evidence(source,root,[j],out)
            self.assertEqual(report['candidates_with_extracted_public_email'],1)
            self.assertEqual(report['recommendation_ready_profiles_added'],0)
            with sqlite3.connect(out) as c:observation=json.loads(c.execute('SELECT observation_json FROM observations').fetchone()[0])
            self.assertEqual(len(observation['sha256']),64)
            self.assertIn('pending',observation['identity_status'] if 'pending' in observation['identity_status'] else observation['source_kind'])
            self.assertTrue(observation['observed_at'])
            with self.assertRaises(ValueError):web.compile_evidence(source,root,[j],out)

    def test_fetch_resumes_and_does_not_follow_redirects_implicitly(self):
        with tempfile.TemporaryDirectory() as folder:
            j=web.job('https://acme.eu/','source_listed_site',['cordis:1:DE'])
            class Result:stdout='{"http_code":301,"exitcode":47}';returncode=47
            with patch.object(web.subprocess,'run',return_value=Result()) as run:
                self.assertEqual(web.fetch_jobs(folder,[j]),{'failed_or_redirect':1})
                args=run.call_args.args[0]
                self.assertEqual(args[args.index('--max-redirs')+1],'0')
                self.assertEqual(web.fetch_jobs(folder,[j]),{'already_attempted':1})
                self.assertEqual(run.call_count,1)

    def test_explicit_public_email_obfuscation_is_normalised_without_guessing(self):
        address='collaboration@acme.eu';key=67;encoded=bytes([key]+[b^key for b in address.encode()]).hex()
        page=self.page('<span class="__cf_email__" data-cfemail="'+encoded+'">[email protected]</span><p>office [at] acme [dot] eu</p>')
        data=web.extract(page,'https://acme.eu/')
        self.assertEqual({e['email'] for e in data['emails']},{address,'office@acme.eu'})
        self.assertTrue(all('pending' in e['status'] for e in data['emails']))
        self.assertTrue(all('not_tested'==e['deliverability'] for e in data['emails']))
        self.assertEqual(web.extract(self.page('<p>Our emails usually use firstname.lastname format</p>'))['emails'],[])

    def test_malformed_public_email_encoding_does_not_crash_or_invent_address(self):
        page=self.page('<span data-cfemail="not-hex">[email protected]</span><span data-cfemail="">Unknown</span>')
        self.assertEqual(web.extract(page)['emails'],[])
