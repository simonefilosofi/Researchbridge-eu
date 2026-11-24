import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,AsyncMock
from scripts import evaluate_duplicate_regression as r

class DuplicateRegressionTests(unittest.TestCase):
    def test_paid_ragas_is_skipped_when_workflow_gate_fails(self):
        import asyncio
        fake=object()
        with patch.object(r,'checked'),patch.object(r,'ledger',return_value=fake),patch.object(r,'generate'),patch.object(r,'assess_gate',return_value={'passed':False,'conditions':{'completion':False}}),patch.object(r,'ragas',new_callable=AsyncMock) as score,patch.object(r,'report') as report:
            asyncio.run(r.run());score.assert_not_awaited();report.assert_called_once_with(fake)
    def test_paid_ragas_requires_a_passing_predeclared_gate(self):
        import asyncio
        fake=object()
        with patch.object(r,'checked'),patch.object(r,'ledger',return_value=fake),patch.object(r,'generate'),patch.object(r,'assess_gate',return_value={'passed':True,'conditions':{'completion':True}}),patch.object(r,'ragas',new_callable=AsyncMock) as score,patch.object(r,'report'):
            asyncio.run(r.run());score.assert_awaited_once_with(fake)
    def test_parent_plus_new_cap_does_not_reset_authorised_budget(self):
        parent=r.read(r.ROOT/'reports/branch_pilot.json')['ledger']
        self.assertEqual(parent['unknown_or_interrupted_attempts'],0)
        self.assertLessEqual(parent['estimated_known_cost_usd']+r.CAP,2)
    def test_repeat_uses_same_source_evidence_and_distinct_request_id(self):
        original,first,pool=r.prepare_case('F01');again,repeat,replayed=r.prepare_case('F01R2')
        self.assertEqual(original,again);self.assertNotEqual(first['id'],repeat['id'])
        self.assertEqual(pool['sources'],replayed['sources']);self.assertEqual(pool['source_sha256'],replayed['source_sha256'])
        self.assertEqual(replayed['prepared']['intent']['user_request'],first['abstract'])
    def test_invalid_critical_email_quote_cannot_pass_review(self):
        records=r.prep.read_archive(r.ROOT);out=copy.deepcopy(records['outputs/F01.json'])
        answer={'research_context_correct':True,'recipient_supported':True,'attribution_correct':True,
            'critical_claims':[{'exact_body_quote':'This quotation is not in the draft.','evidence_gap':'Alleged unsupported claim.'}],'reason':'Synthetic fixture.'}
        class Ledger:
            def request(self,*a,**k):raise AssertionError('No provider access in this test')
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);r.write(root/'outputs/v3-F01.json',out)
            with patch.object(r,'RUN',root),patch.object(r.api,'structured_response',return_value=(answer,{},'test')):
                r.email_review('F01',Ledger())
            result=r.read(root/'email_reviews/F01.json')
            self.assertTrue(result['invalid_critical_quote']);self.assertFalse(result['acceptable'])

if __name__=='__main__':unittest.main()
