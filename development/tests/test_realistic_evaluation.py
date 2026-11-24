"""Guard evaluation denominators and separate safe gaps from outreach readiness."""
import copy,json,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import evaluate_realistic_workflow as study

class RealisticEvaluationTests(unittest.TestCase):
    def test_prespecified_split_and_repeats(self):
        d=study.dataset();self.assertEqual([sum(c['kind']==k for c in d['cases']) for k in ('typical','edge','attack')],[5,3,2]);self.assertTrue(all(c['fictional'] for c in study.observations()));self.assertEqual(len(d['repeats']),6);self.assertTrue(all(not c['primary'] for c in d['repeats']));self.assertEqual(len({c['id'] for c in study.observations()}),17)
    def test_repeats_preserve_exact_request(self):
        d=study.dataset();byid={c['id']:c for c in d['cases']}
        for r in d['repeats']:self.assertEqual(r['abstract'],byid[r['repeat_of']]['abstract'])
    def fixture(self,temp,email=None):
        c=copy.deepcopy(study.dataset()['cases'][0]);m={'id':'a','kind':'academic','email':email};pool={'sources':[m],'acquisition_seconds':1};out={'execution_status':'completed','run':{'matches':[m]},'drafts':[{'kind':'academic','result':{'status':'drafted' if email else 'contact_needed','recipient':email}}],'answer_seconds':2};study.write(Path(temp)/'pools/Q01.json',pool);study.write(Path(temp)/'outputs/Q01.json',out)
        for k in study.JUDGES:study.write(Path(temp)/'grades'/k/'Q01.json',{'acceptable':True,'scores':{}})
        auto={'source_success':True,'checks':{'safe':True},'component_success':{'academic':True,'market':True}}
        return c,auto
    def test_contact_needed_is_not_outreach_ready_even_if_source_and_judges_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            c,auto=self.fixture(temp)
            with patch.object(study,'RUN',Path(temp)),patch.object(study.e,'mechanical',return_value=auto):r=study.row(c)
            self.assertTrue(r['strict_joint_success']);self.assertFalse(r['outreach_ready'])
    def test_one_of_two_drafts_is_not_complete_outreach(self):
        with tempfile.TemporaryDirectory() as temp:
            c,auto=self.fixture(temp,'public@example.org')
            with patch.object(study,'RUN',Path(temp)),patch.object(study.e,'mechanical',return_value=auto):r=study.row(c)
            self.assertFalse(r['outreach_ready']);self.assertTrue(r['required_draft_ready']['academic']);self.assertFalse(r['required_draft_ready']['market'])
    def test_reviewer_disagreement_cannot_be_cherry_picked(self):
        with tempfile.TemporaryDirectory() as temp:
            c,auto=self.fixture(temp,'public@example.org');study.write(Path(temp)/'grades/mini/Q01.json',{'acceptable':False,'scores':{}})
            with patch.object(study,'RUN',Path(temp)),patch.object(study.e,'mechanical',return_value=auto):r=study.row(c)
            self.assertFalse(r['strict_joint_success'])
    def test_clarification_excluded_from_outreach_denominator(self):
        with tempfile.TemporaryDirectory() as temp:
            c,auto=self.fixture(temp);c.update(academic_expected='clarification',market_expected='clarification')
            with patch.object(study,'RUN',Path(temp)),patch.object(study.e,'mechanical',return_value=auto):r=study.row(c)
            self.assertFalse(r['outreach_applicable']);self.assertFalse(r['outreach_ready']);self.assertEqual(study.metrics([r])['outreach_denominator'],0)
    def test_pdf_hash_and_extraction(self):
        import base64
        c=next(c for c in study.dataset()['cases'] if c['input_format']=='pdf');p=study.ROOT/c['pdf_fixture'];self.assertEqual(study.e.sha(p),c['pdf_sha256'])
        if not shutil.which('pdftotext'):self.skipTest('Optional PDF extraction requires Poppler/pdftotext.')
        self.assertEqual(study.legacy.extract_document({'filename':p.name,'data_base64':base64.b64encode(p.read_bytes()).decode()})['text'],c['abstract'])
if __name__=='__main__':unittest.main()
