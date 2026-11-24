import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import evaluate_calibrated_check as c

class CalibratedCheckTests(unittest.TestCase):
    def test_parent_cost_and_new_cap_stay_below_original_authorisation(self):
        parent=c.read(c.ROOT/'reports/duplicate_regression.json')
        self.assertEqual(parent['ledger']['unknown_or_interrupted_attempts'],0)
        self.assertLessEqual(parent['combined_cost_usd']+c.CAP,2)
    def test_conditional_market_expectation_uses_market_sources_only(self):
        case={'id':'case','market_expected':'conditional','academic_expected':'shortlist'}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);data=root/'data';run=root/'run'
            c.write(run/'pools/case.json',{'sources':[{'id':'academic:a','kind':'academic'},{'id':'company:b','kind':'market'}]})
            class Ledger:
                def request(self,*a,**k):raise AssertionError('No paid calls permitted in this test')
            for market_relevance,expected in [(0,'abstain'),(2,'shortlist')]:
                c.write(run/'labels/case.json',{'labels':{'academic:a':{'relevance':2},'company:b':{'relevance':market_relevance}}})
                with patch.object(c,'DATA',data),patch.object(c,'RUN',run),patch.object(c,'cases',return_value=[case]):c.label_all(Ledger())
                resolved=c.read(data/'resolved_cases.json')[0]
                self.assertEqual(resolved['market_expected'],expected)
                self.assertEqual(case['market_expected'],'conditional')

if __name__=='__main__':unittest.main()
