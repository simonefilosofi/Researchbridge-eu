import unittest
from scripts import compare_generation_models as compare

class ModelComparisonTests(unittest.TestCase):
    def test_paired_schedule_covers_both_models_and_balances_order(self):
        spec={'discovery_cases':[{'id':'D1'},{'id':'D2'}],'claim_cases':[{'id':'C1'}]}
        jobs=compare.schedule(spec)
        self.assertEqual(len(jobs),6)
        for index in range(3):self.assertEqual({model for _,model in jobs[index*2:index*2+2]},set(compare.MODELS))
        self.assertEqual(jobs[0][1],compare.MODELS[0]);self.assertEqual(jobs[2][1],compare.MODELS[1])
    def test_grade_input_withholds_arm_expected_labels_and_trace(self):
        record={'model':'secret-model','arm':'secret-arm','case':{'request':'Request','required_behaviour':'Behaviour','expected_status':'supported'},
            'run':{'status':'incomplete','findings':None,'trace':[{'model':'secret-model'}]},'sources':{},
            'verification':{'status':'completed','model':'secret-model','budget':{},'checks':[]}}
        payload=compare.review_payload(record)
        self.assertNotIn('secret-',str(payload));self.assertNotIn('expected_status',str(payload));self.assertNotIn('trace',str(payload))
    def test_critical_failure_or_missing_behaviour_cannot_pass_grade(self):
        grade={'scores':{'a':{'score':2},'b':{'score':None}},'required_behaviours_met':True,'critical_failures':[]}
        self.assertTrue(compare.score_acceptance(grade));grade['critical_failures']=['invented_evidence'];self.assertFalse(compare.score_acceptance(grade))
        grade['critical_failures']=[];grade['required_behaviours_met']=False;self.assertFalse(compare.score_acceptance(grade))
