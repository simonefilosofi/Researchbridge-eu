"""Industry role scope, evidence types and no-demand-validation controls."""
import copy
import unittest
from unittest.mock import patch
from scripts.industry_knowledge import IndustryKnowledge
from scripts.industry_agent import attach_findings, run_industry_agent, PLAN


class IndustryAgentTests(unittest.TestCase):
    def setUp(self):
        self.knowledge=IndustryKnowledge(method='bm25')
        self.records=[r for r in self.knowledge.records.values() if r['sector']=='heat_pumps']
        def first(kind):return next(r['id'] for r in self.records if r['entity_type']==kind)
        self.proposal={'opportunities':[{'application_hypothesis':'Test an incremental diagnostic method.',
            'potential_user_hypothesis':'Installers, subject to interviews.','potential_buyer_hypothesis':'Service firms, not confirmed.',
            'problem_ids':[first('industry_problem')],'solution_ids':[first('existing_solution')],
            'constraint_ids':[first('adoption_constraint')],'organisation_ids':[],
            'validation_questions':['What workflow is used?','What incremental benefit matters?','Who decides on procurement?'],
            'next_validation_step':'Confirm data access and compare with the existing solution.',
            'unknowns':['Willingness to pay is unknown.']}]}

    def test_planner_query_bound_matches_actual_industry_tool_boundary(self):
        from scripts.scientific_agent import PLAN_SCHEMA
        self.assertEqual(PLAN['properties']['query']['maxLength'],350)
        self.assertEqual(PLAN_SCHEMA['properties']['query']['maxLength'],350)
        self.knowledge.search_knowledge('heat '+'x'*345,'heat_pumps')
        with self.assertRaises(ValueError):self.knowledge.search_knowledge('heat '+'x'*346,'heat_pumps')

    def test_academic_entity_types_cannot_be_requested(self):
        with self.assertRaises(ValueError):self.knowledge.search_knowledge('heat pump','heat_pumps',entity_types=['research_project'])

    def test_unknown_source_ids_cannot_be_read(self):
        with self.assertRaises(ValueError):self.knowledge.read_source(['invented'])

    def test_unsupported_sector_returns_no_evidence_without_embeddings(self):
        with patch('scripts.industry_knowledge.embed') as embeddings:
            result=self.knowledge.search_knowledge('medieval musical notation','other')
        embeddings.assert_not_called();self.assertEqual(result['results'],[])

    def test_problem_cannot_be_substituted_with_vendor_solution(self):
        wrong=copy.deepcopy(self.proposal);wrong['opportunities'][0]['problem_ids']=wrong['opportunities'][0]['solution_ids']
        with self.assertRaises(ValueError):attach_findings(wrong,self.records)

    def test_source_paraphrases_are_attributed_and_demand_stays_unvalidated(self):
        result=attach_findings(self.proposal,self.records);op=result['opportunities'][0]
        self.assertIn('pay for',op['commercial_validation_question']);self.assertFalse(op['demand_validated']);self.assertEqual(op['evidence']['problem'][0]['representation'],'reviewed_paraphrase')
        self.assertTrue(op['evidence']['problem'][0]['source_url'].startswith('https://'))

    def test_empty_problem_evidence_is_rejected(self):
        wrong=copy.deepcopy(self.proposal);wrong['opportunities'][0]['problem_ids']=[]
        with self.assertRaises(ValueError):attach_findings(wrong,self.records)

    def test_insufficient_coverage_has_no_application_generation(self):
        replies=[{'action':'search_knowledge','query':'medieval music','sector':'other','source_ids':[],'reason':'Check corpus coverage.'},
                 {'action':'finish','query':'','sector':'other','source_ids':[],'reason':'No relevant evidence.'}]
        with patch('scripts.industry_agent.structured_response',side_effect=[(r,{},'test') for r in replies]) as model:
            result=run_industry_agent('Medieval musical notation','Explore industry potential',self.knowledge,model='test')
        self.assertEqual(result['status'],'insufficient_evidence');self.assertEqual(result['findings']['opportunities'],[])
        self.assertEqual(model.call_count,1)
        self.assertIn('does not establish',result['coverage_explanations'][0]['explanation'])

    def test_discovered_constraint_omission_gets_one_bounded_read_opportunity(self):
        hits=self.knowledge.search_knowledge('heat pump remote monitoring','heat_pumps')['results']
        ids=[r['id'] for r in hits if r['entity_type']!='adoption_constraint']
        constraint=next(r['id'] for r in hits if r['entity_type']=='adoption_constraint')
        proposal=copy.deepcopy(self.proposal)
        for field,kind in [('problem_ids','industry_problem'),('solution_ids','existing_solution'),('constraint_ids','adoption_constraint')]:
            proposal['opportunities'][0][field]=[next(r['id'] for r in hits if r['entity_type']==kind)]
        replies=[{'action':'read_source','source_ids':ids,'query':'','sector':'heat_pumps','reason':'Read relevant notes.'},
            {'action':'finish','source_ids':[],'query':'','sector':'heat_pumps','reason':'Finish too early.'},
            {'action':'read_source','source_ids':[constraint],'query':'','sector':'heat_pumps','reason':'Read missing constraint.'},proposal]
        with patch('scripts.industry_agent.structured_response',side_effect=[(r,{},'test') for r in replies]) as model:
            result=run_industry_agent('Low-power sensing','Investigate servicing',self.knowledge,model='test',max_models=4)
        self.assertEqual(result['status'],'hypotheses');self.assertEqual(model.call_count,4)
        self.assertIn(constraint,result['trace'][1]['completion_feedback']['discovered_unread_ids'])
        self.assertFalse(result['findings']['opportunities'][0]['demand_validated'])

    def test_scope_and_budgets_stop_invalid_or_repeated_actions(self):
        reply={'action':'search_knowledge','query':'heat pump','sector':'heat_pumps','source_ids':[],'reason':'Check coverage.'}
        with patch('scripts.industry_agent.structured_response',return_value=(reply,{},'test')):
            result=run_industry_agent('Music history','Commercial potential',self.knowledge,model='test')
        self.assertEqual(result['status'],'incomplete');self.assertIn('Repeated',result['error']);self.assertIsNone(result['findings'])


if __name__=='__main__':unittest.main()
