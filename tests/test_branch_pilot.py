import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import evaluate_branch_pilot as p,prepare_branch_evaluation as prep

class BranchPilotTests(unittest.TestCase):
    def test_failed_generation_keeps_required_coverage_but_no_perfect_ragas_score(self):
        case={'id':'case','abstract':'Need a thermal measurement method.','purpose':'collaboration','academic_expected':'shortlist','market_expected':'shortlist'}
        pool={'source_sha256':prep.hashlib.sha256(json.dumps([],sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'sources':[], 'academic_retrieval':None,'prepared':{'candidates':[]}}
        out={'source_sha256':pool['source_sha256'],'run':None,'drafts':[],'execution_status':'failed'}
        s=prep.build_sample(case,out,pool,{},'academic','candidate')
        self.assertEqual(s['expected_behaviour'],'shortlist');self.assertFalse(s['selection_metrics']['source_supported_shortlist'])
        self.assertFalse(s['public_email_and_draft']);self.assertTrue(all(not r['applicable'] for r in prep.metric_inputs([s])))
    def test_paired_means_never_compare_different_case_coverage(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);data=root/'data';run=root/'runtime';data.mkdir();units=[]
            for cid in ('F01','F02'):
                for arm in p.ARMS:
                    identifier='-'.join([cid,'academic',arm,'recommendation_faithfulness'])
                    unit={'case_id':cid,'branch':'academic','arm':arm,'metric':'recommendation_faithfulness','unit':'recommendation','id':identifier,'applicable':True,'sample':{}}
                    units.append(unit);value=None if cid=='F01' and arm=='candidate' else .2 if cid=='F01' else .4 if arm=='previous' else .8
                    p.write(run/'ragas'/(identifier+'.json'),{k:v for k,v in unit.items() if k!='sample'}|{'value':value,'error':'A first-outcome failure' if value is None else None})
            p.write(data/'ragas_inputs.json',units)
            class Ledger:
                def summary(self):return {'estimated_known_cost_usd':0,'ceiling_usd':2}
            with patch.object(p,'ROOT',root),patch.object(p,'DATA',data),patch.object(p,'RUN',run):result=p.report(Ledger())
            metric=result['ragas_paired']['academic']['recommendation_faithfulness']
            self.assertEqual(metric['paired_cases'],['F02']);self.assertEqual(metric['means'],{'previous':.4,'candidate':.8})
            self.assertEqual(metric['coverage']['candidate']['errors_or_missing'],1)

if __name__=='__main__':unittest.main()
