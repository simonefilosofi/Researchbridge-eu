import gzip,hashlib,json,sqlite3,tempfile,unittest
from pathlib import Path
from scripts.select_market_corpus import build,read_entity,search

class MarketSelectionTests(unittest.TestCase):
    def fixture(self,folder):
        r=Path(folder);profiles=[];sources=[];reviews=[];queue=[]
        for mid,mode in [('A','email'),('B','official_form'),('C',None),('D','email_only'),('E','unreviewed'),('F','identity_pending')]:
            desc='Acme '+mid+' develops battery storage equipment and provides engineering services for energy research.'
            queue.append({'market_id':mid,'name':'Acme '+mid,'country':'DE','description_leads':[] if mid=='D' else [{'text':desc,'kind':'project_objective' if mid=='E' else 'inspected_profile_description'}],
                'public_email_leads':[{'email':'secretmailtoken@acme.eu'}] if mid in ('A','D') else [],'current_project_count':1,'current_link_as_of':'2026-11-18','current_project_portal_form_available_in_source':True})
            if mid in ('D','E'):continue
            sid='source_'+mid;url='https://acme.eu/'+mid;raw='Acme '+mid+' official company description. secretmailtoken@acme.eu';p=r/(sid+'.html');p.write_text(raw);sha=hashlib.sha256(p.read_bytes()).hexdigest()
            source={'id':sid,'url':url,'source_kind':'official_organisation_page','review':'assistant_inspected_official_page','observed_at':'2026-11-18','sha256':sha,'archive_path':p.name,'excerpt':raw}
            contacts=[] if mode is None else [{'kind':'email' if mode=='email' else 'official_form','value':'secretmailtoken@acme.eu' if mode=='email' else url,'purpose':'Research enquiry','scope':'Company team','source_id':sid}]
            profile={'market_id':mid,'display_name':'Acme '+mid,'entity_type':'company','description':desc,'description_source_id':sid,'identity_note':'Official source name/country matches for research discovery.','identity_source_ids':[sid],'contacts':contacts,'review_gaps':['Engagement availability remains unknown']}
            review={'market_id':mid,'decision':'identity_pending' if mid=='F' else 'allow_description_for_discovery','description_source_id':sid,'identity_source_ids':[sid],'description_sha256':hashlib.sha256(desc.encode()).hexdigest(),'source_sha256':{sid:sha}}
            profiles.append(profile);sources.append(source);reviews.append(review)
        q=r/'queue.gz'
        with gzip.open(q,'wt') as f:
            for item in queue:f.write(json.dumps(item)+'\n')
        p=r/'profiles.json';p.write_text(json.dumps({'profiles':profiles,'sources':sources}));v=r/'reviews.json';v.write_text(json.dumps({'reviews':reviews}))
        return q,p,v,r/'out.db',r/'export',r

    def test_missing_email_does_not_block_reviewed_descriptions_and_contact_states_differ(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder);report=build(*args)
            found=search(args[3],'battery');self.assertEqual({x['entity']['market_id'] for x in found},{'A','B','C'})
            self.assertEqual(read_entity(args[3],'A')['contact_state'],'email_available_requires_review')
            self.assertEqual(read_entity(args[3],'B')['contact_state'],'official_page_or_form_available')
            self.assertEqual(read_entity(args[3],'C')['contact_state'],'contact_research_needed')
            self.assertEqual(report['matching_eligible_descriptions'],3)
            self.assertFalse(read_entity(args[3],'A')['send_ready'])
            self.assertFalse(read_entity(args[3],'A')['contacts'][0]['recipient_approved'])

    def test_email_only_unreviewed_and_identity_pending_entities_cannot_bypass_retrieval(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder);build(*args)
            for mid in ['D','E','F']:
                with self.subTest(mid=mid),self.assertRaisesRegex(ValueError,'no description approved'):read_entity(args[3],mid)
            with sqlite3.connect(args[3]) as c:self.assertEqual(c.execute('SELECT count(*) FROM selection').fetchone()[0],6)

    def test_emails_remain_metadata_and_original_inputs_are_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder);before=[p.read_bytes() for p in args[:3]];build(*args)
            self.assertEqual(search(args[3],'secretmailtoken'),[])
            self.assertEqual(read_entity(args[3],'A')['contacts'][0]['value'],'secretmailtoken@acme.eu')
            self.assertEqual(before,[p.read_bytes() for p in args[:3]])
            with self.assertRaisesRegex(ValueError,'new selection database'):build(*args)

    def test_editing_approved_description_requires_a_new_review(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder);p=json.loads(args[1].read_text());p['profiles'][0]['description']='Acme now claims to provide a completely different service for investors and venture capital.';args[1].write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'changed after review'):build(*args)

    def test_changed_archive_and_unreviewed_contact_purpose_fail_the_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder);(args[-1]/'source_A.html').write_text('Changed official source')
            with self.assertRaisesRegex(ValueError,'Archive hash mismatch'):build(*args)
        with tempfile.TemporaryDirectory() as folder:
            args=self.fixture(folder);p=json.loads(args[1].read_text());del p['profiles'][0]['contacts'][0]['purpose'];args[1].write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'Unreviewed contact purpose'):build(*args)
