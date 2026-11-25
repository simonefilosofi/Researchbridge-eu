import base64,io,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from scripts.discovery_portal import DiscoveryPortal,extract_document

class PortalTests(unittest.TestCase):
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
