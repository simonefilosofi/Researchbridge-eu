"""Shared-budget enforcement, conditional delegation and lossless limitations handoff."""
import json
import unittest
from unittest.mock import patch
from scripts.execution_budget import RunBudget, BudgetExceeded, budget_scope, charge_tool, current_budget
from scripts.openai_client import structured_response, embed
from scripts.coordinator import run_coordinator
from scripts.scientific_agent import run_scientific_agent


def response(value):
    return {'status':'completed','model':'test','usage':{'input_tokens':10,'output_tokens':5},
            'output':[{'content':[{'type':'output_text','text':json.dumps(value)}]}]}


def intake(route):
    return {'route':route,'scientific_task':'Low-power sensing for heat pumps' if route!='clarification' else '',
        'academic_need':'Complementary embedded-sensor research' if route in ('scientific','both') else '',
        'industry_goal':'Investigate European servicing applications' if route in ('industry','both') else '',
        'clarification_questions':['What specific research task?'] if route=='clarification' else [],
        'reason':'Use only requested evidence roles.'}


class SharedBudgetTests(unittest.TestCase):
    def test_failed_provider_call_counts_and_usage_stays_unknown(self):
        budget=RunBudget(max_models=1)
        with budget_scope(budget),patch('scripts.openai_client.request',side_effect=RuntimeError('connection failed')):
            with self.assertRaises(RuntimeError):structured_response([],{},'test')
            with self.assertRaises(BudgetExceeded):structured_response([],{},'test')
        self.assertEqual(budget.counts['model_calls'],1)
        self.assertIsNone(budget.events[0]['usage']);self.assertEqual(budget.events[0]['status'],'failed')
        self.assertIsNone(current_budget())

    def test_provider_timeout_uses_remaining_shared_deadline(self):
        clock=[0];budget=RunBudget(seconds=1,clock=lambda:clock[0]);clock[0]=.25
        with budget_scope(budget),patch('scripts.openai_client.request',return_value=response({'ready':True})) as provider:
            structured_response([],{},'test',timeout=90)
        self.assertLessEqual(provider.call_args.kwargs['timeout'],.75)
        self.assertGreater(provider.call_args.kwargs['timeout'],0)

    def test_embedding_calls_are_tracked_separately(self):
        budget=RunBudget(max_models=0,max_embeddings=1)
        raw={'model':'test','data':[{'index':0,'embedding':[1,0]}],'usage':{'total_tokens':3}}
        with budget_scope(budget),patch('scripts.openai_client.request',return_value=raw):
            embed(['one source'],'test')
            with self.assertRaises(BudgetExceeded):embed(['second source'],'test')
        self.assertEqual(budget.counts['model_calls'],0);self.assertEqual(budget.counts['embedding_calls'],1)

    def test_tools_share_deadline_and_nested_budget_cannot_reset_it(self):
        clock=[0];budget=RunBudget(max_tools=1,seconds=1,clock=lambda:clock[0])
        with budget_scope(budget):
            charge_tool('first')
            with self.assertRaises(BudgetExceeded):charge_tool('second')
            with self.assertRaises(ValueError):
                with budget_scope(RunBudget()):pass
            clock[0]=2
            with self.assertRaises(BudgetExceeded):budget.timeout()
        self.assertEqual(budget.counts['tool_calls'],1)


class CoordinatorTests(unittest.TestCase):
    def test_scientific_route_never_constructs_or_calls_industry(self):
        with patch('scripts.openai_client.request',return_value=response(intake('scientific'))), \
             patch('scripts.coordinator.run_scientific_agent',return_value={'status':'recommendations','findings':{'recommendations':[]}}) as scientific, \
             patch('scripts.coordinator.AcademicTools'),patch('scripts.coordinator.IndustryKnowledge') as industry_tools, \
             patch('scripts.coordinator.run_industry_agent') as industry:
            result=run_coordinator('Academic connections only',model='test')
        scientific.assert_called_once();industry.assert_not_called();industry_tools.assert_not_called()
        self.assertEqual(result['budget']['counts']['delegations'],1)
        self.assertEqual(result['specialists']['industry']['status'],'not_requested')

    def test_industry_route_never_constructs_or_calls_scientific(self):
        with patch('scripts.openai_client.request',return_value=response(intake('industry'))), \
             patch('scripts.coordinator.run_industry_agent',return_value={'status':'insufficient_evidence','findings':{'opportunities':[]}}), \
             patch('scripts.coordinator.IndustryKnowledge'),patch('scripts.coordinator.AcademicTools') as academic_tools, \
             patch('scripts.coordinator.run_scientific_agent') as scientific:
            result=run_coordinator('Industry only',model='test')
        scientific.assert_not_called();academic_tools.assert_not_called()
        self.assertEqual(result['coverage_gaps'],['industry']);self.assertEqual(result['status'],'completed')
        message=result['coverage_explanations'][0]
        self.assertEqual(message['role'],'industry');self.assertIn('does not establish',message['explanation'])
        self.assertTrue(message['next_step'])

    def test_clarification_calls_no_specialists_or_tools(self):
        with patch('scripts.openai_client.request',return_value=response(intake('clarification'))), \
             patch('scripts.coordinator.run_industry_agent') as industry,patch('scripts.coordinator.run_scientific_agent') as scientific, \
             patch('scripts.coordinator.IndustryKnowledge') as industry_tools,patch('scripts.coordinator.AcademicTools') as academic_tools:
            result=run_coordinator('Something with research',model='test')
        for mock in (industry,scientific,industry_tools,academic_tools):mock.assert_not_called()
        self.assertEqual(result['status'],'clarification')
        self.assertEqual(result['budget']['counts']['model_calls'],1)
        self.assertEqual(result['budget']['counts']['delegations'],0)

    def test_combined_handoff_preserves_unknowns_and_demand_status(self):
        unknowns=['External data access unverified.','Airborne acquisition is not established.','Long limitation: '+'x'*600]
        academic={'status':'recommendations','findings':{'recommendations':[{'project_id':'P','relationship':'complementarity',
                  'unknowns':unknowns,'evidence':[{'passage_id':'source-P'}]}]}}
        commercial={'status':'hypotheses','findings':{'opportunities':[{'demand_validated':False}]}}
        with patch('scripts.openai_client.request',return_value=response(intake('both'))), \
             patch('scripts.coordinator.AcademicTools'),patch('scripts.coordinator.IndustryKnowledge'), \
             patch('scripts.coordinator.run_scientific_agent',return_value=academic), \
             patch('scripts.coordinator.run_industry_agent',return_value=commercial) as industry:
            result=run_coordinator('Academic and industry',model='test')
        context=industry.call_args.kwargs['scientific_context']
        self.assertEqual(context['academic_leads'][0]['unknowns'],unknowns)
        self.assertFalse(result['findings']['industry']['opportunities'][0]['demand_validated'])
        self.assertEqual(result['budget']['counts']['delegations'],2)

    def test_real_specialist_provider_calls_cannot_reset_global_limit(self):
        # Router consumes one call; actual scientific loop consumes the second and is then blocked.
        decision={'action':'finish','query':'','project_id':'','reason':'No evidence available.'}
        replies=[response(intake('both')),response(decision)]
        with patch('scripts.openai_client.request',side_effect=replies) as provider, \
             patch('scripts.coordinator.AcademicTools') as tools, \
             patch('scripts.coordinator.run_industry_agent') as industry:
            tools.return_value.mode='catalogue_bm25';tools.return_value.as_of='2026-11-16';tools.return_value.read={}
            # Finish with no read evidence uses only two calls total; no call remains for industry.
            result=run_coordinator('Both',budget=RunBudget(max_models=2),model='test')
        industry.assert_not_called();self.assertEqual(provider.call_count,2)
        self.assertEqual(result['specialists']['industry']['status'],'blocked')
        self.assertEqual(result['budget']['counts']['model_calls'],2)

    def test_real_evidence_tool_consumes_shared_budget(self):
        from scripts.industry_knowledge import IndustryKnowledge
        knowledge=IndustryKnowledge(method='bm25');budget=RunBudget(max_tools=1)
        with budget_scope(budget):
            found=knowledge.search_knowledge('heat pump diagnostics','heat_pumps')
            with self.assertRaises(BudgetExceeded):knowledge.read_source([found['results'][0]['id']])
        self.assertEqual(budget.counts['tool_calls'],1);self.assertEqual(knowledge.read,{})

    def test_literal_research_statement_is_preserved_when_industry_intake_omits_task(self):
        raw=intake('industry');raw['scientific_task']=''
        with patch('scripts.openai_client.request',return_value=response(raw)):
            result=run_coordinator('My research is low-power fault detection. Explore industry applications only.',model='test',route_only=True)
        self.assertEqual(result['route'],'industry')
        self.assertEqual(result['intake']['scientific_task'],'low-power fault detection')
        self.assertEqual(result['intake']['task_origin'],'explicit_statement')

    def test_missing_route_fields_force_clarification_before_delegation(self):
        incomplete=intake('both');incomplete['scientific_task']=''
        with patch('scripts.openai_client.request',return_value=response(incomplete)), \
             patch('scripts.coordinator.run_industry_agent') as industry,patch('scripts.coordinator.run_scientific_agent') as scientific:
            result=run_coordinator('Both but unspecified',model='test')
        industry.assert_not_called();scientific.assert_not_called();self.assertEqual(result['route'],'clarification')


if __name__=='__main__':unittest.main()
