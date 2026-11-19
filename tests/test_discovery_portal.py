import base64,io,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from scripts.discovery_portal import DiscoveryPortal,extract_document

class PortalTests(unittest.TestCase):
    def fixture(self,folder):
        r=Path(folder);(r/'data/market').mkdir(parents=True)
        (r/'data/academic_contact_entities.json').write_text(json.dumps({'entities':[{'entity_id':'university:acme','name':'Acme University','country':'DE','source_names':['ACME UNIVERSITY']}]}))
        (r/'data/academic_contact_sources.json').write_text(json.dumps({'sources':[{'entity_id':'university:acme','url':'https://acme.eu/research','retrieved_at':'2026-11-18','annotations':{'research@acme.eu':{'role':'Research office','priority':10}}}]}))
        (r/'data/market/matching_corpus.json').write_text(json.dumps({'sources':[{'id':'about','url':'https://industry.eu/about','observed_at':'2026-11-18'},{'id':'contact','url':'https://industry.eu/contact','observed_at':'2026-11-18'}]}))
        academic={'passages':[{'project_id':'P1','title':'Heat pump sensing','source_url':'https://cordis.europa.eu/project/id/P1','source_updated_at':'2026-11-18','start_date':'2025-01-01','end_date':'2029-01-01','text':'The project investigates temperature sensing for industrial heat pumps.','participants':[{'name':'ACME UNIVERSITY','country':'DE','role':'coordinator','ended':'false'}]}],'method':'bm25'}
        entity={'entity':{'market_id':'cordis:1:DE','display_name':'Industry Research','country':'DE','entity_type':'engineering_consultancy','description':'Research and industrial energy engineering services.','description_source_url':'https://industry.eu/about','description_source_id':'about','identity_note':'Official source matched.','review_gaps':['Interest unconfirmed'],'contacts':[{'kind':'email','value':'research@industry.eu','purpose':'Research enquiry','scope':'Published team','source_id':'contact'}]}}
        return DiscoveryPortal(r,r/'state'),academic,entity
    def test_local_search_is_source_bound_and_draft_recipient_is_prefilled(self):
        with tempfile.TemporaryDirectory() as folder:
            portal,academic,entity=self.fixture(folder)
            with patch('scripts.discovery_portal.rag_pilot.retrieve',return_value=academic),patch('scripts.discovery_portal.select_market_corpus.search',return_value=[entity]),patch('scripts.discovery_portal.openai_client.structured_response') as model:
                run=portal.discover({'abstract':'Industrial heat pump sensing and validation for maintenance applications.','mode':'local'})
            model.assert_not_called();self.assertEqual(len(run['matches']),2)
            m=run['matches'][0];self.assertEqual(m['email'],'research@acme.eu');self.assertIn('not a verified project investigator',m['contacts'][0]['scope'])
            draft=portal.draft({'discovery_id':run['id'],'match_id':m['id'],'sender':'Researcher','mode':'template'})
            self.assertEqual(draft['recipient'],'research@acme.eu');self.assertIn(m['source_url'],draft['body'])
            with self.assertRaises(ValueError):portal.draft({'discovery_id':run['id'],'match_id':'invented','sender':'Researcher','mode':'template'})
    def test_funding_filter_does_not_promote_a_consultant_to_investor(self):
        with tempfile.TemporaryDirectory() as folder:
            portal,academic,entity=self.fixture(folder)
            with patch('scripts.discovery_portal.rag_pilot.retrieve',return_value=academic),patch('scripts.discovery_portal.select_market_corpus.search',return_value=[entity]):
                run=portal.discover({'abstract':'Heat pump technology needing early stage funding and research validation.','mode':'local','purpose':'funding'})
            self.assertFalse(any(m['kind']=='market' for m in run['matches']))
    def test_missing_email_does_not_invent_contact_and_duplicate_university_is_collapsed(self):
        with tempfile.TemporaryDirectory() as folder:
            portal,academic,entity=self.fixture(folder);academic['passages'].append(dict(academic['passages'][0],project_id='P2'));entity['entity']['contacts']=[]
            with patch('scripts.discovery_portal.rag_pilot.retrieve',return_value=academic),patch('scripts.discovery_portal.select_market_corpus.search',return_value=[entity]):run=portal.discover({'abstract':'Research about industrial heat pump operation and temperature sensing.','mode':'local'})
            self.assertEqual(sum(m['kind']=='academic' for m in run['matches']),1)
            draft=portal.draft({'discovery_id':run['id'],'match_id':'cordis:1:DE','sender':'Researcher','mode':'template'})
            self.assertEqual(draft['status'],'contact_needed');self.assertNotIn('recipient',draft)
    def test_model_cannot_publish_an_unretrieved_entity(self):
        with tempfile.TemporaryDirectory() as folder:
            portal,academic,entity=self.fixture(folder)
            with patch('scripts.discovery_portal.rag_pilot.retrieve',return_value=academic),patch('scripts.discovery_portal.select_market_corpus.search',return_value=[entity]),patch('scripts.discovery_portal.openai_client.load_environment',return_value={'key_configured':True,'generation_model':'test'}),patch('scripts.discovery_portal.openai_client.structured_response',return_value=({'matches':[{'id':'invented'}]}, {}, 'test')):
                with self.assertRaisesRegex(ValueError,'Invalid candidate'):portal.discover({'abstract':'Research on industrial heat pump sensing for energy efficiency.','mode':'live'})
    def test_uploads_and_path_validation(self):
        self.assertEqual(extract_document({'filename':'research.txt','data_base64':base64.b64encode(b'Research abstract about battery energy storage.').decode()})['text'],'Research abstract about battery energy storage.')
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Research on energy storage.</w:t></w:r></w:p></w:body></w:document>')
        self.assertIn('energy storage',extract_document({'filename':'research.docx','data_base64':base64.b64encode(stream.getvalue()).decode()})['text'])
        for data in [{'filename':'research.exe','data_base64':'YWJj'},{'filename':'research.txt','data_base64':'!bad'},{'filename':'research.txt','data_base64':'A'*2800001}]:
            with self.subTest(data=data['filename']),self.assertRaises(ValueError):extract_document(data)
        with tempfile.TemporaryDirectory() as folder:
            p=DiscoveryPortal(state=folder)
            with self.assertRaises(ValueError):p.load('../../secrets')
