"""Control checks for clarification gating and source attachment."""
import copy
import unittest
from unittest.mock import patch
from scripts.research_workflow import assess_request, attach_evidence, source_sentences, run_research, select_leads


class ResearchWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.context=[{'id':'passage-A','project_id':'A','title':'Project A',
            'text':'We plan clinical validation.  External access is not established.',
            'source_url':'https://example.org/A','source_updated_at':'2026-01-01','participants':[]}]
        self.sentences=source_sentences(self.context)
        self.selection={'recommendations':[{'project_id':'A','relationship':'complementarity',
            'rationale':'A potential validation lead.','sentence_ids':[self.sentences[0]['id']],
            'unknowns':['External access and willingness need verification.']}]}

    def test_evidence_is_copied_from_source_not_generated(self):
        answer=attach_evidence(self.selection,self.sentences,self.context)
        quote=answer['recommendations'][0]['evidence'][0]['quote']
        self.assertEqual(quote,'We plan clinical validation.')
        self.assertIn(quote,self.context[0]['text'])
        for sentence in self.sentences:self.assertIn(sentence['text'],self.context[0]['text'])

    def test_unknown_and_cross_project_sentence_ids_fail(self):
        for identifier in ['invented',self.sentences[0]['id']]:
            selection=copy.deepcopy(self.selection)
            selection['recommendations'][0]['sentence_ids']=[identifier]
            sentences=copy.deepcopy(self.sentences)
            if identifier!='invented':sentences[0]['project_id']='B'
            with self.assertRaises(ValueError):attach_evidence(selection,sentences,self.context)

    def test_clarification_stops_before_retrieval_or_selection(self):
        assessment={'status':'clarification','scientific_task':'','wanted_contribution':'',
                    'clarification_questions':['Which task?']}
        with patch('scripts.research_workflow.assess_request',return_value=assessment), \
             patch('scripts.research_workflow.retrieve') as retrieval, \
             patch('scripts.research_workflow.select_leads') as selection:
            result=run_research('medical AI')
        retrieval.assert_not_called();selection.assert_not_called()
        self.assertIsNone(result['retrieval'])

    def test_missing_essential_field_forces_clarification(self):
        result={'scientific_task':'','wanted_contribution':'comparable work','clarification_questions':[]}
        with patch('scripts.research_workflow.structured_response',return_value=(result,{},'test')):
            assessment=assess_request('I study medical AI',model='test')
        self.assertEqual(assessment['status'],'clarification')
        self.assertTrue(assessment['clarification_questions'])

    def test_source_selection_cannot_bypass_request_gate(self):
        with patch('scripts.research_workflow.structured_response') as model:
            with self.assertRaises(ValueError):select_leads({'status':'clarification'},self.context,model='test')
        model.assert_not_called()

    def test_invalid_source_id_is_corrected_once_without_clarification_escape(self):
        bad=copy.deepcopy(self.selection);bad['recommendations'][0]['sentence_ids']=['invented']
        with patch('scripts.research_workflow.structured_response',side_effect=[(bad,{'input_tokens':2},'test'),(self.selection,{'input_tokens':3},'test')]) as model:
            result=select_leads({'status':'ready','scientific_task':'imaging','wanted_contribution':'validation'},self.context,model='test')
        self.assertEqual(model.call_count,2)
        self.assertEqual(result['answer']['status'],'recommendations')
        self.assertEqual(result['usage']['input_tokens'],5)


if __name__=='__main__':unittest.main()
