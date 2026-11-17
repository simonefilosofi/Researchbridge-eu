"""Agent control tests: scope, source access, budgets and evidence provenance."""
import copy
import unittest
from unittest.mock import patch
from scripts.scientific_agent import AcademicTools, attach_proposals, run_scientific_agent, explicit_relationship
from scripts.research_workflow import source_sentences

READY={'status':'ready','scientific_task':'brain tumour segmentation','wanted_contribution':'comparable work',
       'clarification_questions':[],'usage':{'input_tokens':10,'output_tokens':5}}


class FakeAcademicTools:
    mode='catalogue_bm25';as_of='2026-11-16'
    def __init__(self):
        self.read={};self.known=set()
        self.source={'id':'project:A:objective','project_id':'A','title':'Project A',
            'text':'The project plans interpretable brain tumour segmentation.',
            'source_url':'https://example.org/A','source_updated_at':'2026-01-01','participants':[]}
    def search_knowledge(self,query,timeout=90):
        self.known.add('A');return {'results':[{'project_id':'A','title':'Project A'}]}
    def read_source(self,pid):
        if pid not in self.known:raise ValueError('Read denied')
        self.read[pid]=self.source;return self.source


def action(name,query='',pid=''):
    return {'action':name,'query':query,'project_id':pid,'reason':'Investigate academic evidence.'}


class ScientificAgentTests(unittest.TestCase):
    def proposal(self,tools):
        sid=source_sentences([tools.source])[0]['id']
        return {'recommendations':[{'project_id':'A','relationship':'similarity',
            'rationale':'Comparable planned segmentation work.','sentence_ids':[sid],
            'unknowns':['Modality and willingness need checking.'],
            'candidate_capability':'Planned interpretable segmentation research.',
            'user_contribution':'Their stated segmentation research; resources unverified.',
            'partner_contribution':'Discuss a methodological comparison, subject to confirmation.',
            'proposed_joint_step':'Compare methods and evaluation protocols before discussing access.'}]}

    def test_model_chooses_tools_and_finishes_with_only_read_evidence(self):
        tools=FakeAcademicTools()
        replies=[action('search_knowledge','brain segmentation'),action('read_source',pid='A'),action('finish'),self.proposal(tools)]
        with patch('scripts.scientific_agent.assess_request',return_value=READY), \
             patch('scripts.scientific_agent.structured_response',side_effect=[(r,{'input_tokens':2},'test') for r in replies]) as model:
            result=run_scientific_agent('Find comparable work',tools,model='test')
        self.assertEqual(result['status'],'recommendations')
        self.assertEqual(result['counts'],{'model_calls':5,'tool_calls':2})
        self.assertEqual([t['action'] for t in result['trace']],['search_knowledge','read_source','finish'])
        quote=result['findings']['recommendations'][0]['evidence'][0]['quote']
        self.assertIn(quote,tools.source['text'])
        properties=model.call_args.args[1]['properties']['recommendations']['items']['properties']
        self.assertEqual(properties['project_id']['enum'],['A'])
        self.assertEqual(properties['sentence_ids']['items']['enum'],[source_sentences([tools.source])[0]['id']])
        self.assertNotIn('enum',properties['rationale'])

    def test_explicit_profile_skips_extraction_and_unused_tool_fields_are_ignored(self):
        tools=FakeAcademicTools()
        replies=[action('search_knowledge','brain',pid='unused'),
                 action('read_source',query='unused query',pid='A'),action('finish'),self.proposal(tools)]
        with patch('scripts.scientific_agent.assess_request') as assess, \
             patch('scripts.scientific_agent.structured_response',side_effect=[(r,{},'test') for r in replies]):
            result=run_scientific_agent('Reviewed profile',tools,model='test',profile={
                'scientific_task':'Brain tumour segmentation','wanted_contribution':'Comparable work'})
        assess.assert_not_called();self.assertEqual(result['status'],'recommendations')
        self.assertEqual(result['counts'],{'model_calls':4,'tool_calls':2})

    def test_user_contribution_and_capability_are_attached_from_inputs(self):
        tools=FakeAcademicTools();proposal=self.proposal(tools)
        proposal['recommendations'][0]['candidate_capability']='Independent datasets available immediately.'
        proposal['recommendations'][0]['user_contribution']='User will lead the consortium.'
        answer=attach_proposals(proposal,[tools.source],READY)
        lead=answer['recommendations'][0]
        self.assertEqual(lead['user_contribution']['stated_research'],READY['scientific_task'])
        self.assertEqual(lead['candidate_capability']['statements'],[tools.source['text']])

    def test_explicit_relationship_respects_only_unambiguous_leading_intent(self):
        self.assertEqual(explicit_relationship({'wanted_contribution':'Comparable work on forest mapping'}),'similarity')
        self.assertEqual(explicit_relationship({'wanted_contribution':'Complementary numerical modelling expertise'}),'complementarity')
        self.assertIsNone(explicit_relationship({'wanted_contribution':'Similar or complementary research'}))
        self.assertIsNone(explicit_relationship({'wanted_contribution':'I do not want similar work'}))

    def test_repeated_read_finalises_with_existing_evidence_without_another_tool_call(self):
        tools=FakeAcademicTools()
        replies=[action('search_knowledge','brain'),action('read_source',pid='A'),
                 action('read_source',pid='A'),self.proposal(tools)]
        with patch('scripts.scientific_agent.structured_response',side_effect=[(r,{},'test') for r in replies]):
            result=run_scientific_agent('explicit profile',tools,model='test',profile={
                'scientific_task':'Brain tumour segmentation','wanted_contribution':'Comparable work'})
        self.assertEqual(result['status'],'recommendations')
        self.assertEqual(result['counts']['tool_calls'],2)
        self.assertIn('already read',result['trace'][-1]['termination'])

    def test_vague_request_never_invokes_agent_tools(self):
        assessment=dict(READY,status='clarification',scientific_task='',wanted_contribution='')
        with patch('scripts.scientific_agent.assess_request',return_value=assessment), \
             patch('scripts.scientific_agent.structured_response') as model, \
             patch('scripts.scientific_agent.AcademicTools') as tools:
            result=run_scientific_agent('medical AI',model='test')
        self.assertEqual(result['status'],'clarification');model.assert_not_called();tools.assert_not_called()

    def test_unknown_project_cannot_be_read(self):
        tools=AcademicTools.__new__(AcademicTools);tools.known=set();tools.read={}
        with patch('scripts.scientific_agent.read_project') as reader:
            with self.assertRaises(ValueError):tools.read_source('invented')
        reader.assert_not_called()

    def test_repeated_action_stops_without_publishing_partial_recommendations(self):
        tools=FakeAcademicTools();decision=action('search_knowledge','brain')
        with patch('scripts.scientific_agent.assess_request',return_value=READY), \
             patch('scripts.scientific_agent.structured_response',return_value=(decision,{},'test')):
            result=run_scientific_agent('find similar work',tools,model='test')
        self.assertEqual(result['status'],'incomplete');self.assertIn('Repeated',result['error'])
        self.assertIsNone(result['findings']);self.assertEqual(result['counts']['tool_calls'],1)

    def test_budget_failure_preserves_trace_and_does_not_publish(self):
        tools=FakeAcademicTools()
        replies=[action('search_knowledge','brain'),action('read_source',pid='A'),action('finish')]
        with patch('scripts.scientific_agent.assess_request',return_value=READY), \
             patch('scripts.scientific_agent.structured_response',side_effect=[(r,{},'test') for r in replies]):
            result=run_scientific_agent('find similar work',tools,model='test',max_models=3)
        self.assertEqual(result['status'],'incomplete');self.assertIn('Model-call limit',result['error'])
        self.assertEqual(result['counts']['model_calls'],3);self.assertIsNone(result['findings'])

    def test_proposal_cannot_cite_an_unread_project(self):
        tools=FakeAcademicTools();proposal=self.proposal(tools)
        proposal['recommendations'][0]['project_id']='B'
        with self.assertRaises(ValueError):attach_proposals(proposal,[tools.source])

    def test_expired_deadline_stops_before_assessment(self):
        with patch('scripts.scientific_agent.time.monotonic',side_effect=[0,100,101]), \
             patch('scripts.scientific_agent.assess_request') as model:
            result=run_scientific_agent('find similar work',model='test',seconds=1)
        model.assert_not_called();self.assertEqual(result['status'],'incomplete')
        self.assertIn('deadline',result['error'])


if __name__=='__main__':unittest.main()
