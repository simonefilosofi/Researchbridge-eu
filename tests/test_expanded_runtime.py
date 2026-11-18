"""Expanded role scope and restoration must preserve the frozen baseline."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from scripts import expanded_runtime,industry_agent,industry_knowledge,verify_proposal,coordinator


class ExpandedRuntimeTests(unittest.TestCase):
    def test_schema_factories_and_prompts_restore_after_exception(self):
        original=(industry_agent.PLAN,industry_agent.PLAN_PROMPT,industry_knowledge.SECTORS,coordinator.AcademicTools,verify_proposal.SEARCH_DECISION)
        with self.assertRaisesRegex(RuntimeError,'stop'):
            with expanded_runtime.activate('expanded'):
                self.assertIn('public_policy_social_impact',industry_agent.PLAN['properties']['sector']['enum'])
                self.assertNotIn('Covered sectors are heat_pumps and forest_inventory.',industry_agent.PLAN_PROMPT)
                self.assertIs(coordinator.AcademicTools,expanded_runtime.ExpandedAcademicTools)
                self.assertIn('organisational_innovation',verify_proposal.SEARCH_DECISION['properties']['sector']['enum'])
                raise RuntimeError('stop')
        self.assertEqual(original,(industry_agent.PLAN,industry_agent.PLAN_PROMPT,industry_knowledge.SECTORS,coordinator.AcademicTools,verify_proposal.SEARCH_DECISION))

    def test_new_sector_retrieval_stays_typed_and_blocks_unknown_read(self):
        with expanded_runtime.activate('expanded'):
            knowledge=expanded_runtime.ExpandedIndustryKnowledge(method='bm25')
            result=knowledge.search_knowledge('hybrid work coordination','organisational_innovation')
            self.assertTrue(result['results'])
            self.assertTrue(all(r['sector']=='organisational_innovation' for r in result['results']))
            with self.assertRaises(ValueError):knowledge.read_source(['ec_heat_industry_problem_1'])
            self.assertEqual(knowledge.search_knowledge('uncovered','other')['results'],[])

    def test_source_tampering_is_rejected(self):
        data=json.loads(expanded_runtime.DATA.read_text());data['records'][-1]['text']='Changed source'
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.json';path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'content changed'):expanded_runtime.ExpandedIndustryKnowledge(path=path,method='bm25')

    def test_baseline_cannot_observe_another_threads_expanded_globals(self):
        entered=threading.Event();release=threading.Event();observed=[]
        def expanded():
            with expanded_runtime.activate('expanded'):
                entered.set();release.wait(2)
        def baseline():
            with expanded_runtime.activate('baseline'):observed.append(tuple(industry_knowledge.SECTORS))
        first=threading.Thread(target=expanded);second=threading.Thread(target=baseline)
        first.start();self.assertTrue(entered.wait(1));second.start()
        release.set();first.join(2);second.join(2)
        self.assertEqual(observed,[('heat_pumps','forest_inventory','other')])

    def test_explicit_industry_research_statement_is_preserved_without_inventing_fields(self):
        with patch.object(expanded_runtime,'ROUTE',return_value={'scientific_task':'hybrid-team coordination','route':'industry'}) as intake:
            result=expanded_runtime.route_request('I study hybrid-team coordination. Industry only.')
        self.assertEqual(intake.call_args.kwargs['task'],'hybrid-team coordination')
        self.assertEqual(result['task_origin'],'expanded_explicit_statement')
        with patch.object(expanded_runtime,'ROUTE',return_value={'route':'clarification'}) as intake:
            result=expanded_runtime.route_request('Help me find someone.')
        self.assertIsNone(intake.call_args.kwargs['task']);self.assertEqual(result['route'],'clarification')

    def test_expanded_final_strings_are_bounded_without_changing_baseline(self):
        original=industry_agent.FINAL
        with expanded_runtime.activate('expanded'):
            fields=industry_agent.FINAL['properties']['opportunities']['items']['properties']
            self.assertEqual(fields['validation_questions']['maxItems'],4)
            self.assertEqual(fields['validation_questions']['items']['maxLength'],240)
            self.assertEqual(fields['unknowns']['items']['maxLength'],220)
        self.assertIs(industry_agent.FINAL,original)
