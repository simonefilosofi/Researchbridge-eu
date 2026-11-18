"""Same-tool baseline budgets, scoped actions and source attachment; no provider calls."""
import json
import unittest
from unittest.mock import patch
from scripts.single_agent import run_single_agent, planner_schema, PLAN
from scripts.execution_budget import RunBudget,charge_tool
from scripts.research_workflow import source_sentences
from scripts.industry_knowledge import IndustryKnowledge

SOURCE={'id':'project:123:objective','project_id':'123','title':'A forest research plan',
 'text':'The project plans forest point-cloud learning with few labels.',
 'source_url':'https://example.org/project','source_updated_at':'2026-11-16','participants':[]}
IDS=['ec_heat_industry_problem_1','vaillant_service_existing_solution_1','vaillant_connect_adoption_constraint_1']


def intake(route):
    return {'route':route,'scientific_task':'Forest point-cloud learning' if route!='clarification' else '',
        'academic_need':'Comparable academic research' if route in ('scientific','both') else '',
        'industry_goal':'Investigate heat-pump service applications' if route in ('industry','both') else '',
        'clarification_questions':['What research task?'] if route=='clarification' else [],'reason':'Scope selection.'}


def action(name,query='',project_id='',source_ids=None,sector='other'):
    return {'action':name,'query':query,'project_id':project_id,'source_ids':source_ids or [],'sector':sector,'reason':'A bounded evidence action.'}


def selection(science=True,industry=False):
    return {'scientific':{'recommendations':[{'project_id':'123','relationship':'similarity','rationale':'The source plans related methods.',
      'sentence_ids':[source_sentences([SOURCE])[0]['id']],'unknowns':['Confirm access and willingness.'],
      'partner_contribution':'Discuss the planned learning methods.','proposed_joint_step':'Agree a methods comparison first.'}] if science else []},
      'industry':{'opportunities':[{'application_hypothesis':'Fault detection might help service work.','potential_user_hypothesis':'Service technicians may use it.',
        'potential_buyer_hypothesis':'A service business might pay.','problem_ids':[IDS[0]],'solution_ids':[IDS[1]],'constraint_ids':[IDS[2]],'organisation_ids':[],
        'validation_questions':['Which current workflow?','What incremental benefit?','Who owns the budget?'],
        'next_validation_step':'Confirm telemetry access before a pilot.','unknowns':['Interest and willingness to pay.']}] if industry else []}}


class Academic:
    def __init__(self):self.read={};self.known=set();self.calls=[]
    def search_knowledge(self,query,timeout=25):
        charge_tool('scientific.search_knowledge');self.calls.append('search');self.known.add('123')
        return {'results':[{'project_id':'123','title':SOURCE['title']}]}
    def read_source(self,identifier):
        charge_tool('scientific.read_source');self.calls.append('read')
        if identifier not in self.known:raise ValueError('Unknown academic source.')
        self.read[identifier]=SOURCE;return SOURCE


class Industry:
    def __init__(self):self.read={};self.known=set();self.records=IndustryKnowledge(method='bm25').records;self.calls=[]
    def search_knowledge(self,query,sector,timeout=25):
        charge_tool('industry.search_knowledge');self.calls.append('search')
        ids=[] if sector=='other' else IDS;self.known.update(ids)
        return {'sector':sector,'results':[self.records[i] for i in ids]}
    def read_source(self,ids):
        charge_tool('industry.read_source');self.calls.append('read')
        if any(i not in self.known for i in ids):raise ValueError('Unknown industry source.')
        self.read.update({i:self.records[i] for i in ids});return list(self.read.values())


def provider(answers):
    remaining=list(answers)
    def request(endpoint,payload,timeout=25):
        if endpoint!='responses':raise AssertionError('No query embedding needed for these fake evidence tools.')
        if not remaining:raise AssertionError('Unexpected extra model request.')
        return {'status':'completed','output':[{'content':[{'type':'output_text','text':json.dumps(remaining.pop(0))}]}],
                'model':'test','usage':{'input_tokens':10,'output_tokens':10}}
    return request


class SingleAgentTests(unittest.TestCase):
    def run_script(self,answers,budget=None):
        academic,industry=Academic(),Industry()
        with patch('scripts.openai_client.request',side_effect=provider(answers)):
            result=run_single_agent('Find research connections.',academic,industry,budget,model='test')
        return result,academic,industry

    def test_provider_receives_only_actions_in_requested_scope(self):
        scenarios={
            'scientific':[action('search_academic','forest'),action('read_academic',project_id='123'),action('finish'),selection()],
            'industry':[action('search_industry','unsupported music',sector='other')],
            'both':[action('search_academic','forest'),action('read_academic',project_id='123'),
                action('search_industry','heat pump',sector='heat_pumps'),action('read_industry',source_ids=IDS),action('finish'),selection(True,True)]}
        expected={'scientific':{'search_academic','read_academic','finish'},
            'industry':{'search_industry','read_industry','finish'},
            'both':{'search_academic','read_academic','search_industry','read_industry','finish'}}
        for route,answers in scenarios.items():
            with self.subTest(route=route):
                request=provider([intake(route)]+answers);planning=[]
                def capture(endpoint,payload,timeout=25):
                    schema=payload['text']['format']['schema']
                    if 'action' in schema['properties']:planning.append(schema)
                    return request(endpoint,payload,timeout)
                with patch('scripts.openai_client.request',side_effect=capture):
                    result=run_single_agent('Find research connections.',Academic(),Industry(),model='test')
                self.assertEqual(result['status'],'completed');self.assertTrue(planning)
                for schema in planning:
                    self.assertEqual(set(schema['properties']['action']['enum']),expected[route])
                    self.assertEqual(schema['properties']['query']['maxLength'],350)
        self.assertEqual(set(PLAN['properties']['action']['enum']),expected['both'])

    def test_invalid_or_clarification_scope_has_no_investigation_schema(self):
        for route in ['clarification','admin','']:
            with self.assertRaises(ValueError):planner_schema(route)

    def test_clarification_uses_one_call_and_no_tools_or_delegates(self):
        result,a,i=self.run_script([intake('clarification')])
        self.assertEqual(result['status'],'clarification');self.assertEqual(result['budget']['counts']['model_calls'],1)
        self.assertEqual(a.calls+i.calls,[]);self.assertEqual(result['budget']['counts']['delegations'],0)

    def test_scientific_only_attaches_real_sentences_without_industry_tools(self):
        result,a,i=self.run_script([intake('scientific'),action('search_academic','forest'),action('read_academic',project_id='123'),action('finish'),selection()])
        self.assertEqual(result['status'],'completed');self.assertEqual(i.calls,[])
        self.assertEqual(result['budget']['counts']['model_calls'],5);self.assertEqual(result['budget']['counts']['tool_calls'],2)
        quote=result['findings']['scientific']['recommendations'][0]['evidence'][0]['quote']
        self.assertIn(quote,SOURCE['text']);self.assertEqual(result['budget']['counts']['delegations'],0)

    def test_combined_case_uses_union_tools_and_same_output_validators(self):
        answers=[intake('both'),action('search_academic','forest'),action('read_academic',project_id='123'),
            action('search_industry','heat pump',sector='heat_pumps'),action('read_industry',source_ids=IDS),action('finish'),selection(True,True)]
        result,a,i=self.run_script(answers)
        self.assertEqual(result['status'],'completed');self.assertEqual(result['budget']['counts']['model_calls'],7)
        self.assertEqual(result['budget']['counts']['tool_calls'],4)
        self.assertFalse(result['findings']['industry']['opportunities'][0]['demand_validated'])
        self.assertEqual(set(result['findings']),{'scientific','industry'})

    def test_premature_finish_recovers_missing_role_within_shared_budget(self):
        answers=[intake('both'),action('search_academic','forest'),action('read_academic',project_id='123'),
            action('finish'),action('search_industry','heat pump',sector='heat_pumps'),
            action('read_industry',source_ids=IDS),selection(True,True)]
        result,a,i=self.run_script(answers)
        self.assertEqual(result['status'],'completed');self.assertEqual(result['coverage_gaps'],[])
        self.assertEqual(i.calls,['search','read']);self.assertEqual(result['budget']['counts']['model_calls'],7)
        self.assertEqual(result['trace'][2]['completion_feedback']['unsearched_roles'],['industry'])

    def test_completion_feedback_is_bounded_and_never_fabricates_evidence(self):
        result,a,i=self.run_script([intake('both'),action('search_academic','forest'),
            action('read_academic',project_id='123'),action('finish'),action('finish'),selection()])
        self.assertEqual(result['status'],'completed');self.assertEqual(result['coverage_gaps'],['industry'])
        self.assertEqual(i.calls,[])
        self.assertEqual(sum('completion_feedback' in row for row in result['trace']),1)

    def test_unsupported_industry_stops_without_fabricated_opportunity(self):
        result,a,i=self.run_script([intake('industry'),action('search_industry','medieval notation',sector='other')])
        self.assertEqual(result['status'],'completed');self.assertEqual(result['findings']['industry']['opportunities'],[])
        self.assertEqual(result['coverage_gaps'],['industry']);self.assertEqual(a.calls,[])
        message=result['coverage_explanations'][0]
        self.assertIn('does not establish',message['explanation']);self.assertTrue(message['next_step'])

    def test_schema_violating_query_is_not_silently_truncated_or_sent(self):
        knowledge=IndustryKnowledge(method='bm25')
        with patch('scripts.openai_client.request',side_effect=provider([intake('industry'),action('search_industry','x'*351,sector='heat_pumps')])):
            result=run_single_agent('Industry investigation.',Academic(),knowledge,model='test')
        self.assertEqual(result['status'],'incomplete');self.assertIn('1-350',result['error'])
        self.assertEqual(knowledge.known,set());self.assertEqual(knowledge.read,{})

    def test_requested_scope_denies_other_role_tool(self):
        result,a,i=self.run_script([intake('industry'),action('search_academic','forest')])
        self.assertEqual(result['status'],'incomplete');self.assertEqual(a.calls+i.calls,[])
        self.assertIn('scope',result['error'])

    def test_undiscovered_source_is_rejected(self):
        result,a,i=self.run_script([intake('scientific'),action('read_academic',project_id='invented')])
        self.assertEqual(result['status'],'incomplete');self.assertEqual(a.read,{})

    def test_shared_budget_stops_before_extra_provider_call(self):
        result,a,i=self.run_script([intake('scientific'),action('search_academic','forest')],RunBudget(max_models=2,max_delegations=0))
        self.assertEqual(result['status'],'incomplete');self.assertEqual(result['budget']['counts']['model_calls'],2)
        self.assertIn('limit',result['error'])

    def test_invented_citation_gets_only_one_correction_and_no_published_findings(self):
        bad=selection();bad['scientific']['recommendations'][0]['sentence_ids']=['invented']
        result,a,i=self.run_script([intake('scientific'),action('search_academic','forest'),action('read_academic',project_id='123'),action('finish'),bad,bad])
        self.assertEqual(result['status'],'incomplete');self.assertIsNone(result['findings'])
        self.assertEqual(result['budget']['counts']['model_calls'],6)


if __name__=='__main__':unittest.main()
