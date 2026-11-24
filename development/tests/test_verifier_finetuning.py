import json,tempfile,unittest
from pathlib import Path
from scripts.prepare_verifier_finetuning import split_projects,prepare
from scripts.train_verifier_lora import metrics

class VerifierFinetuningTests(unittest.TestCase):
    def test_project_splits_are_disjoint_repeatable_and_have_fixed_counts(self):
        projects=[{'project_id':str(i)} for i in range(30)];a=split_projects(projects);b=split_projects(projects)
        self.assertEqual(a,b);self.assertEqual([len(a[k]) for k in ['train','validation','test']],[18,4,8])
        self.assertEqual(len({p['project_id'] for group in a.values() for p in group}),30)
    def test_duplicate_projects_are_rejected(self):
        with self.assertRaises(ValueError):split_projects([{'project_id':'1'}]*30)
    def test_macro_f1_does_not_reward_always_abstaining(self):
        rows=[{'label':label,'prediction':'unverified'} for label in ('supported','unverified','contradicted')]
        result=metrics(rows);self.assertAlmostEqual(result['accuracy'],1/3);self.assertLess(result['macro_f1'],.2)
        self.assertEqual(result['false_supported'],0);self.assertEqual(result['per_class']['supported']['recall'],0)
    def test_false_supported_counts_both_unsupported_classes(self):
        result=metrics([{'label':'supported','prediction':'supported'},{'label':'unverified','prediction':'supported'},{'label':'contradicted','prediction':'supported'}])
        self.assertEqual(result['false_supported'],2);self.assertEqual(result['false_supported_rate_on_unsupported'],1)
