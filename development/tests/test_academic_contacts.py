"""Public contact evidence, exact affiliation matching and safe DB merge controls."""
import base64
import json
from pathlib import Path
import tempfile
import sqlite3
from types import SimpleNamespace
import unittest
from scripts.academic_contacts import PublicEmailMarkup, reviewed_html, matching_entities, scoped_suggestions, import_archive, seed_contacts, link_catalogue_contacts
from scripts.application_store import ApplicationStore
from scripts.contacts import ContactBook, extract


class AcademicContactsTests(unittest.TestCase):
    def test_public_encodings_and_unicode_mailto_are_decoded_without_scripts(self):
        address='research@example.org'
        cf=bytes([81]+[ord(c)^81 for c in address]).hex()
        def rotate(text):
            out=''
            for char in text:
                n=ord(char)
                for low,high in ((43,58),(64,90),(97,122)):
                    if low<=n<=high:n=(n-low+1)%(high-low+1)+low;break
                out+=chr(n)
            return out
        token=rotate('mailto:az@example.org')
        encoded=base64.b64encode(b'<a href="mailto:person@example.org" class="public">person@example.org</a>').decode()
        page=PublicEmailMarkup()
        page.feed(f'<span data-cfemail="{cf}">hidden</span><a data-mailto-token="{token}" data-mailto-vector="1">email</a><span class="js--decode" data-encoded="{encoded}"></span><a href="mailto:info@example.org%E2%80%A8">office</a><script><a href="mailto:fake@example.org"></a></script>')
        self.assertEqual(page.emails,{address,'az@example.org','person@example.org','info@example.org'})

    def test_only_reviewed_addresses_survive_extraction_and_role_text_is_required(self):
        source={'url':'https://example.org/research','label':'Research Office','route_type':'intermediary','purposes':['academic'],
            'annotations':{'research@example.org':{'required_text':['Research Office'],'person_or_team':'Research Office','route_type':'intermediary','purposes':['academic']}}}
        raw='<h1>Research Office</h1>'+''.join(f'<p>other{i}@example.org</p>' for i in range(70))+'<a href="mailto:research@example.org">Contact</a>'
        records,_=extract(source,reviewed_html(raw,source))
        self.assertEqual([r['address_or_url'] for r in records if r['contact_type']=='email'],['research@example.org'])
        for invalid in [raw.replace('research@example.org','missing@example.org'),raw.replace('Research Office','Admissions')]:
            with self.assertRaises(ValueError):reviewed_html(invalid,source)

    def test_entity_match_requires_exact_source_name_and_country(self):
        registry={'entities':[{'entity_id':'uni','country':'DE','source_names':['UNIVERSITY MANNHEIM']}]}
        self.assertEqual(matching_entities([{'name':'UNIVERSITY MANNHEIM','country':'DE'}],registry),{'uni'})
        for p in [{'name':'UNIVERSITY MANNHEIM APPLIED SCIENCES','country':'DE'},{'name':'UNIVERSITY MANNHEIM','country':'FR'},{'name':'UNIVERSITY MANNHEIM'}]:
            self.assertEqual(matching_entities([p],registry),set())

    def test_specialist_topic_guard_keeps_office_fallback(self):
        class Book:
            sources={'lab':{'topic_terms':['hybrid work']},'office':{}}
            def suggest(self,entity,purpose):return [{'source_id':'lab','id':'lab'},{'source_id':'office','id':'office'}]
        self.assertEqual([r['id'] for r in scoped_suggestions(Book(),{'uni'},'medical imaging')],['office'])
        self.assertEqual([r['id'] for r in scoped_suggestions(Book(),{'uni'},'hybrid work study')],['lab','office'])

    def test_archive_origin_and_repeat_seed_preserve_application_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'source.html').write_text('<h1>Research Office</h1><p>Published research enquiries: research@example.org</p>')
            registry=root/'registry.json'
            registry.write_text(json.dumps({'sources':[{'id':'source','entity_id':'uni','entity_kind':'university','country':'DE','url':'https://example.org/research','label':'Research Office','route_type':'intermediary','purposes':['academic'],'archive_file':'source.html','retrieved_at':'2026-11-18T00:00:00+00:00','annotations':{'research@example.org':{'required_text':['Research Office'],'person_or_team':'Research Office','purposes':['academic'],'route_type':'intermediary'}}}]}))
            result=import_archive(root/'contacts.db',registry,root)
            self.assertEqual(result['email_routes'],1)
            store=ApplicationStore(root/'application.db');book=ContactBook(store,registry)
            rid=store.begin_run('unchanged_user_run',{'request':'Existing user work'})
            seed_contacts(store,root/'contacts.db');seed_contacts(store,root/'contacts.db')
            suggestions=book.suggest('uni','academic')
            email=next(r for r in suggestions if r['contact_type']=='email')
            self.assertEqual(email['retrieval_origin'],'replay');self.assertTrue(email['needs_recheck'])
            self.assertEqual(email['deliverability'],'unverified')
            with store.connection() as conn:
                self.assertEqual(conn.execute('SELECT count(*) FROM contact_checks').fetchone()[0],1)
                self.assertEqual(conn.execute('SELECT kind FROM runs WHERE id=?',(rid,)).fetchone()[0],'unchanged_user_run')
            with self.assertRaises(ValueError):book.confirm(email['id'],'other@example.org',True)

    def test_web_contacts_use_exact_participation_and_visible_scope(self):
        from scripts.web_app import WebApplication
        app=object.__new__(WebApplication)
        app.academic_entities={'entities':[{'entity_id':'uni','country':'IT','source_names':['EXACT UNIVERSITY']}]}
        class Book:
            sources={'office':{}}
            def suggest(self,entity,purpose):return [{'id':'route','source_id':'office'}] if entity=='uni' else []
        app.contacts=Book()
        for country,expected in [('IT',1),('FR',0)]:
            packet={'proposal':{'project_id':'project','academic_participants':[{'name':'EXACT UNIVERSITY','country':country}]}}
            app.store=SimpleNamespace(get_selection=lambda sid:{'role':'scientific','packet_json':json.dumps(packet)})
            result=app.api('/api/contacts',{'selection_id':'selection'})
            self.assertEqual(len(result['contacts']),expected)
            if expected:self.assertIn('not a verified project-team',result['contacts'][0]['coverage_note'])

    def test_project_links_require_id_name_and_country(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);store=ApplicationStore(root/'contacts.db')
            registry=root/'sources.json';registry.write_text('{"sources":[]}');ContactBook(store,registry)
            with store.connection(True) as conn:conn.execute('INSERT INTO contacts VALUES(?,?,?,?,?,?)',('c','s','uni','hash','{}','2026-11-18'))
            with sqlite3.connect(root/'catalogue.db') as conn:
                conn.execute('CREATE TABLE participations(project_id TEXT,organisation_id TEXT,name TEXT,country TEXT,activity_type TEXT)')
                conn.executemany('INSERT INTO participations VALUES(?,?,?,?,?)',[('right','123','EXACT UNIVERSITY','IT','HES'),('wrong-id','456','EXACT UNIVERSITY','IT','HES'),('wrong-country','123','EXACT UNIVERSITY','FR','HES'),('wrong-type','123','EXACT UNIVERSITY','IT','PRC')])
            entities=root/'entities.json';entities.write_text(json.dumps({'entities':[{'entity_id':'uni','name':'University','country':'IT','source_names':['EXACT UNIVERSITY'],'organisation_ids':['123']}]}))
            result=link_catalogue_contacts(store.path,root/'catalogue.db',entities)
            self.assertEqual(result['projects_all_dates'],1)
            with store.connection() as conn:self.assertEqual(conn.execute('SELECT project_id FROM project_contact_routes').fetchone()[0],'right')
