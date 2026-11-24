from email.message import Message
from pathlib import Path
from types import SimpleNamespace
import tempfile,unittest
from unittest.mock import patch
from scripts.web_app import WebApplication,handler

class PortalHTTPContractTests(unittest.TestCase):
    def test_public_assets_are_local_and_cannot_escape_asset_directory(self):
        cls=handler(None)
        for path,status,mime in [('/assets/brand.svg',200,'image/svg+xml'),('/assets/research-architecture.jpg',200,'image/jpeg'),('/assets/../../.env',404,None),('/assets/missing.png',404,None)]:
            with self.subTest(path=path):
                h=object.__new__(cls);h.path=path;h.local=lambda:True;sent=[];h.send=lambda *args:sent.append(args)
                h.do_GET();self.assertEqual(sent[0][0],status)
                if mime:self.assertEqual(sent[0][2],mime)
    def test_discovery_and_draft_jobs_use_the_new_adapter_without_model_calls_in_local_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            app=WebApplication(Path(folder)/'app.db',Path(folder)/'state')
            try:
                with patch.object(app.portal,'discover',return_value={'id':'a'*32,'mode':'local','matches':[]}) as discover:
                    result=app.api('/api/discovery',{'abstract':'Energy research','mode':'local','request_id':'portal-http-local-01'})
                    app.executor.shutdown(wait=True)
                    self.assertEqual(app.job(result['job_id'])['status'],'done');discover.assert_called_once()
                    self.assertEqual(app.ledger.summary()['physical_provider_attempts'],0)
            finally:app.executor.shutdown(wait=True)
