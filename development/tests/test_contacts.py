"""Official-source extraction, cache freshness and user-confirmed recipient provenance."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.contacts import ContactBook, extract, official_url, NoRedirects
from scripts.application_store import ApplicationStore
from scripts.outreach import create_outreach_draft, generate_email
from tests.test_outreach import fixture

HTML='''<html><body><h1>Example Research Lab</h1><p>Contact Alice Example, research coordinator.</p>
<a href="mailto:alice@example.org?subject=Hello">Email Alice</a><p>Office: office@example.org</p>
<script>const email="tracking@example.org";</script><style>fake@example.org</style></body></html>'''


class ContactTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=ApplicationStore(Path(self.tmp.name)/'app.db')
        self.source={'id':'lab','entity_id':'example-lab','entity_kind':'university','label':'Example Research Lab','country':'FI',
            'url':'https://example.org/contact','purposes':['academic'],'route_type':'direct',
            'annotations':{'alice@example.org':{'person_or_team':'Alice Example','role':'Research coordinator','route_type':'direct',
                'purposes':['academic'],'priority':10,'required_text':['Alice Example','research coordinator'],'reason':'Named lab contact.'}}}
        self.registry=Path(self.tmp.name)/'sources.json';self.registry.write_text(json.dumps({'sources':[self.source]}))
        self.book=ContactBook(self.store,self.registry)

    def discover(self,html=HTML):return self.book.discover('example-lab',fetcher=lambda source:html,origin='replay')

    def email(self):return next(r for r in self.book.suggest('example-lab') if r['address_or_url']=='alice@example.org')

    def test_extracts_only_published_mail_links_and_visible_text(self):
        records,text=extract(self.source,HTML)
        emails=[r['address_or_url'] for r in records if r['contact_type']=='email']
        self.assertEqual(emails,['alice@example.org','office@example.org'])
        self.assertNotIn('tracking@example.org',text)
        self.assertEqual(records[0]['person_or_team'],'Alice Example')

    def test_no_email_inference_from_names_or_naming_templates(self):
        records,_=extract(self.source,'<h1>Alice Example</h1><p>Email format firstname.lastname@example.org. Contact our research team.</p>')
        self.assertEqual([r['contact_type'] for r in records],['contact_page'])

    def test_published_component_mail_attribute_supported(self):
        records,_=extract(self.source,'<p>Contact Alice Example, research coordinator.</p><ds-link ds-href="mailto:alice@example.org"></ds-link>')
        self.assertEqual(records[0]['address_or_url'],'alice@example.org')

    def test_missing_label_evidence_does_not_infer_role(self):
        records,_=extract(self.source,HTML.replace('research coordinator','scientific member'))
        self.assertIsNone(records[0]['role']);self.assertEqual(records[0]['label_origin'],'unknown')

    def test_header_injection_multiple_recipients_and_oversized_page_rejected(self):
        for href in ['alice@example.org,bob@example.org','alice@example.org%0ABcc:bob@example.org']:
            records,_=extract(self.source,'<p>Contact the research lab for collaboration information.</p><a href="mailto:'+href+'">Contact</a>')
            self.assertFalse(any(r['contact_type']=='email' for r in records))
        with self.assertRaises(ValueError):extract(self.source,'a'*1_000_001)

    def test_form_route_keeps_official_page_and_cannot_be_email_confirmed(self):
        source=copy.deepcopy(self.source);source['form_route']=True
        self.registry.write_text(json.dumps({'sources':[source]}));self.book=ContactBook(self.store,self.registry)
        self.discover('<h1>Contact our lab</h1><form action="/submit">Tell us about your research</form>')
        route=self.book.suggest('example-lab')[0];self.assertEqual(route['contact_type'],'form')
        with self.assertRaises(ValueError):self.book.confirm(route['id'],'alice@example.org',True)

    def test_unregistered_entity_does_not_make_network_request(self):
        with patch('scripts.contacts.fetch_page') as fetch:
            result=self.book.discover('not-registered')
        fetch.assert_not_called();self.assertEqual(result['status'],'unavailable');self.assertEqual(result['suggestions'],[])

    def test_replay_has_source_provenance_and_requires_recheck(self):
        self.discover();record=self.email()
        self.assertEqual(record['source_url'],self.source['url']);self.assertTrue(record['source_excerpt'])
        self.assertTrue(record['needs_recheck']);self.assertEqual(record['retrieval_origin'],'replay')
        self.assertEqual(record['deliverability'],'unverified')
        self.assertTrue(record['recipient_confirmation_required'])
        reopened=ContactBook(ApplicationStore(self.store.path),self.registry)
        self.assertEqual(reopened.suggest('example-lab')[0]['id'],record['id'])

    def test_failed_recheck_preserves_dated_evidence_without_marking_current(self):
        self.discover()
        def fail(source):raise OSError('Network unavailable')
        result=self.book.discover('example-lab',fetcher=fail)
        self.assertEqual(result['status'],'unavailable');self.assertEqual(self.email()['check_status'],'failed')
        self.assertTrue(self.email()['needs_recheck']);self.assertEqual(self.email()['retrieval_origin'],'replay')

    def test_successful_changed_page_supersedes_old_route_but_retains_history(self):
        self.discover();old=self.email()
        self.discover(HTML.replace('alice@example.org','new@example.org'))
        self.assertNotIn('alice@example.org',[r['address_or_url'] for r in self.book.suggest('example-lab')])
        with self.assertRaises(ValueError):self.book.confirm(old['id'],'alice@example.org',True)
        with self.store.connection() as c:self.assertIsNotNone(c.execute('SELECT id FROM contacts WHERE id=?',(old['id'],)).fetchone())

    def test_thirty_day_old_page_marked_stale(self):
        with patch('scripts.contacts.now',return_value='2020-01-01T00:00:00+00:00'):
            self.discover()
        self.assertEqual(self.email()['check_status'],'stale');self.assertTrue(self.email()['needs_recheck'])

    def test_wrong_recipient_or_missing_confirmation_cannot_reach_generation(self):
        self.discover();record=self.email();run,packet,review=fixture()
        for confirmed,address in [(False,'alice@example.org'),(True,'other@example.org')]:
            with self.assertRaises(ValueError):self.book.confirm(record['id'],address,confirmed)
        with patch('scripts.contacts.ContactBook',return_value=self.book),patch('scripts.outreach.generate_email') as model:
            with self.assertRaises(ValueError):create_outreach_draft(self.store,run,review,'industry',0,'alice@example.org','Demo',contact_id=record['id'])
        model.assert_not_called()

    def test_confirmed_draft_provenance_survives_edits_and_recipient_edit_clears_approval(self):
        self.source['entity_kind']='company';self.source['purposes']=['market_feedback']
        self.source['annotations']['alice@example.org']['purposes']=['market_feedback']
        self.registry.write_text(json.dumps({'sources':[self.source]}));self.book=ContactBook(self.store,self.registry)
        self.discover();record=self.email();run,packet,review=fixture()
        generated={'status':'drafted','subject':'Research invitation','body':'Hello, could we discuss your workflow?','model':'test','usage':{}}
        with patch('scripts.contacts.ContactBook',return_value=self.book),patch('scripts.outreach.generate_email',return_value=generated):
            draft=create_outreach_draft(self.store,run,review,'industry',0,'alice@example.org','Demo',contact_id=record['id'],confirm_contact=True)
        self.assertEqual(draft['recipient_origin'],'published_official_page_user_confirmed')
        self.store.approve_message(draft['message_id'],1,draft['content_hash'],True)
        edited=self.store.edit_message(draft['message_id'],1,'other@example.org',draft['subject'],draft['body'])
        self.assertEqual(edited['recipient_origin'],'user_supplied_unverified')
        self.assertEqual(edited['state'],'DRAFT');self.assertIsNone(edited['approved_hash'])
        metadata=json.loads(edited['metadata_json']);self.assertEqual(metadata['contact']['id'],record['id'])
        self.assertFalse(metadata['contact_matches_recipient'])
        with self.assertRaises(ValueError):self.store.submit_message(edited['message_id'],2,edited['content_hash'])
        self.assertEqual(self.store.history()['mock_submissions'],[])

    def test_registry_annotation_can_exclude_irrelevant_contact_from_purpose(self):
        source=copy.deepcopy(self.source);source['annotations']['office@example.org']={'required_text':[],'purposes':[]}
        self.registry.write_text(json.dumps({'sources':[source]}));self.book=ContactBook(self.store,self.registry)
        self.discover();self.assertEqual(len(self.book.suggest('example-lab','academic')),2) # Alice plus official page

    def test_investment_purpose_is_explicit_in_generation_context(self):
        run,packet,review=fixture()
        with patch('scripts.outreach.structured_response',return_value=({'subject':'Funding fit discussion','body':'Hello, could we discuss commercialisation?'},{},'test')) as model:
            result=generate_email(packet,review,'Demo',model='test',outreach_purpose='investment')
        self.assertEqual(result['status'],'drafted')
        payload=json.loads(model.call_args.args[0][1]['content'])
        self.assertEqual(payload['outreach_purpose'],'investment')
        self.assertNotIn('recipient',payload)

    def test_redirects_and_non_https_source_urls_rejected(self):
        for url in ['http://example.org','https://127.0.0.1/','https://a@example.org/','https://example.org:8080/']:
            with self.assertRaises(ValueError):official_url(url)
        with self.assertRaises(ValueError):NoRedirects().redirect_request(None,None,302,'Found',{},'https://example.org/new')


if __name__=='__main__':unittest.main()
