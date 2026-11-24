import copy,json,unittest
from pathlib import Path
from scripts import prepare_branch_evaluation as e
from scripts import contribution_matching as c

class BranchEvaluationTests(unittest.TestCase):
    def test_precision_uses_fixed_k_and_missing_is_not_a_negative(self):
        labels={'a':{'relevance':2},'b':{'relevance':1}}
        score=e.retrieval_scores(['a','b'],labels)
        self.assertEqual(score['precision_at_3'],1/3)
        self.assertEqual(score['recall_within_labelled_union_at_3'],1)
        self.assertIsNone(e.retrieval_scores(['unknown'],labels)['precision_at_3'])
    def test_retrieval_order_is_not_changed_by_source_labels(self):
        pool={'academic_retrieval':{'passages':[{'project_id':'bad'},{'project_id':'good'}]},'prepared':{'candidates':[{'entity':{'market_id':'company2'}},{'entity':{'market_id':'company1'}}]}}
        self.assertEqual(e.ranked_ids(pool,'academic'),['academic:bad','academic:good'])
        self.assertEqual(e.ranked_ids(pool,'market'),['company2','company1'])
    def test_clarification_has_no_invented_retrieval(self):
        self.assertEqual(e.ranked_ids({'academic_retrieval':None},'academic'),[])
    def test_visible_claims_and_caveats_are_preserved_but_json_ids_are_not(self):
        run={'matches':[{'kind':'academic','id':'internal-42','name':'University','title':'Project','reason':'A deliberately unsupported claim remains visible.','description':'Original evidence.','gaps':['Access remains unverified.'],'contacts':[]}]}
        out=e.recommendation_text(run,'academic')
        self.assertIn('A deliberately unsupported claim remains visible.',out)
        self.assertIn('Access remains unverified.',out);self.assertNotIn('internal-42',out)
        self.assertNotIn('Original evidence.',out)  # Source-reader panel belongs to context, not generated answer.
        self.assertNotIn('University',e.recommendation_text(run,'market'))
    def test_presentation_distinguishes_hypothesis_from_literal_evidence(self):
        quote='The project studies optical measurements.'
        card={'kind':'academic','description':quote,'contribution_bridge':{'quote':quote,'requested_contribution':'Measure a sample','shared_method_or_input':'Optical measurements','compatibility_explanation':'Potential transfer needs investigation.','limitation':'Sample compatibility remains unverified.','question':'Could this method transfer?'}}
        sections=c.presentation(card);self.assertEqual(sections['documented_evidence'],quote)
        self.assertNotIn('Potential transfer needs investigation.',sections['potential_contribution'])
        self.assertIn('Measure a sample',sections['potential_contribution'])
        self.assertEqual(card['contribution_bridge']['compatibility_explanation'],'Potential transfer needs investigation.')
        self.assertIn('Could this method transfer?',sections['potential_contribution'])
        self.assertNotIn('consortium',sections['verification_needed'])
        self.assertIn('project-level',sections['verification_needed'])
    def test_archived_diagnostic_separates_branches_and_excludes_wrong_contexts(self):
        root=Path(__file__).resolve().parents[1];records=e.read_archive(root)
        cases=json.loads((root/'data/contribution_release/cases.json').read_text())['cases'];case=cases[0]
        output=records['outputs/'+case['id']+'.json'];pool=records['pools/'+case['id']+'.json'];labels=records['labels/'+case['id']+'.json']['labels']
        original=copy.deepcopy(output)
        for branch in ('academic','market'):
            sample=e.build_sample(case,output,pool,labels,branch,'current')
            wanted=[s for s in pool['sources'] if s['kind']==branch]
            self.assertEqual(sample['assessment_source_ids'],[s['id'] for s in wanted])
            self.assertEqual(sample['faithfulness_contexts'][:-1],[e.source_text(s) for s in wanted])
            self.assertEqual(sample['retrieved_contexts'],[e.source_text(next(s for s in wanted if s['id']==mid)) for mid in sample['retrieval_ids']])
            self.assertTrue(all(d['match_id'] in sample['returned_ids'] for d in sample['drafts']))
        self.assertEqual(output,original)
    def test_metric_payloads_keep_recommendation_and_email_contexts_separate(self):
        sample={'case_id':'case','arm':'current','branch':'academic','user_input':'Academic need','response':'Recommendation',
            'faithfulness_contexts':['Academic evidence','User context'],'retrieved_contexts':['Actual first','Actual second'],
            'ragas_applicability':{'faithfulness':True,'answer_relevancy':True,'llm_context_precision_without_reference':True},
            'drafts':[{'match_id':'a','user_input':'Write email','response':'Exact draft body','retrieved_contexts':['Bound source','Sender context'],'faithfulness_applicable':True}]}
        rows=e.metric_inputs([sample]);self.assertEqual(len(rows),4)
        self.assertEqual(rows[0]['sample']['retrieved_contexts'],['Academic evidence','User context'])
        self.assertEqual(rows[2]['sample']['retrieved_contexts'],['Actual first','Actual second'])
        self.assertEqual(rows[3]['unit'],'email');self.assertEqual(rows[3]['sample']['response'],'Exact draft body')
        self.assertEqual(rows[3]['sample']['retrieved_contexts'],['Bound source','Sender context'])
    def test_sender_reference_is_from_request_fixture_not_generated_text(self):
        records={'source_snapshot/scripts__evaluate_complete_workflow.py.json':{'text':"payload={'sender':'User Name','institution':'User University'}"}}
        self.assertEqual(e.sender_fixture(records),{'sender':'User Name','institution':'User University'})
        records['source_snapshot/scripts__evaluate_complete_workflow.py.json']['text']='nothing = 1'
        with self.assertRaises(ValueError):e.sender_fixture(records)
    def test_changed_recipient_is_rejected(self):
        root=Path(__file__).resolve().parents[1];records=e.read_archive(root)
        case=json.loads((root/'data/contribution_release/cases.json').read_text())['cases'][0]
        output=copy.deepcopy(records['outputs/'+case['id']+'.json']);output['drafts'][0]['result']['recipient']='invented@example.org'
        with self.assertRaises(ValueError):e.build_sample(case,output,records['pools/'+case['id']+'.json'],records['labels/'+case['id']+'.json']['labels'],output['drafts'][0]['kind'],'current')

if __name__=='__main__':unittest.main()
