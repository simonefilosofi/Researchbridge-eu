"""Representation fairness and validation/test isolation, not model-quality claims."""
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from scripts.compare_embedding_strategies import build_full_abstract,choose,run_comparison
from scripts.embedding_adapter import rank_projects
from scripts.rag_pilot import passages


class EmbeddingStrategyTests(unittest.TestCase):
    def test_full_abstract_preserves_entire_objective_and_project_set(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with sqlite3.connect(root/'catalogue.db') as db:
                db.execute('CREATE TABLE projects(project_id TEXT,title TEXT,acronym TEXT,objective TEXT,source_url TEXT,updated_at TEXT,start_date TEXT,end_date TEXT)')
                db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?,?,?)',('A','Research','R','  Full original objective. Second sentence!  ','https://example.org/A','2026-01-01','2025-01-01','2028-01-01'))
            with sqlite3.connect(root/'windows.db') as db:
                db.execute('CREATE TABLE passages(id TEXT,project_id TEXT,title TEXT,acronym TEXT,text TEXT,source_url TEXT,source_updated_at TEXT,start_date TEXT,end_date TEXT,participants_json TEXT,char_start INTEGER,char_end INTEGER,content_hash TEXT)')
                for i in range(2):db.execute('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(str(i),'A','Research','R','part','https://example.org/A','2026-01-01','2025-01-01','2028-01-01','[]',0,4,'hash'))
                db.execute('CREATE TABLE metadata(key TEXT,value TEXT)');db.executemany('INSERT INTO metadata VALUES(?,?)',[('corpus_fingerprint','parent'),('as_of','2026-11-18')])
            result=build_full_abstract(root/'catalogue.db',root/'windows.db',root/'full.db')
            rows,_,_=passages(root/'full.db')
            self.assertEqual(result['projects'],1);self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['text'],'  Full original objective. Second sentence!  ')
            self.assertEqual(rows[0]['char_start'],0);self.assertEqual(rows[0]['char_end'],len(rows[0]['text']))
            self.assertTrue(build_full_abstract(root/'catalogue.db',root/'windows.db',root/'full.db')['reused'])
            with self.assertRaises(ValueError):build_full_abstract(root/'catalogue.db',root/'windows.db',root/'windows.db')

    def test_selection_follows_recall_then_mrr_then_fewer_vectors(self):
        reports={'full_abstract':{'metrics':{'known_positive_recall_at_5':.8,'mrr_at_10':.7},'vector_count':2},'sliding_window':{'metrics':{'known_positive_recall_at_5':.8,'mrr_at_10':.7},'vector_count':4}}
        self.assertEqual(choose(reports),'full_abstract')
        reports['sliding_window']['metrics']['mrr_at_10']=.71
        self.assertEqual(choose(reports),'sliding_window')
        reports['full_abstract']['metrics']['known_positive_recall_at_5']=.9
        self.assertEqual(choose(reports),'full_abstract')

    def test_ranks_deduplicate_parent_projects(self):
        rows=[{'project_id':'A'},{'project_id':'A'},{'project_id':'B'}]
        self.assertEqual(rank_projects([1.,0.],rows,[[.9,.1],[.95,.05],[.8,.2]]),['A','B'])

    def test_test_run_requires_unchanged_cases_and_preserves_frozen_selection(self):
        dataset={'label_notice':'Synthetic','cases':[{'id':s,'split':s,'project_id':s} for s in ['train','validation','test']]}
        metrics={'known_positive_recall_at_5':1,'mrr_at_10':1}
        validation={'full_abstract':{'corpus_fingerprint':'full','vector_count':2,'metrics':metrics},'sliding_window':{'corpus_fingerprint':'windows','vector_count':4,'metrics':metrics}}
        layouts={'full_abstract':{'db':'full','cache':'cache'},'sliding_window':{'db':'windows','cache':'cache'}}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with patch('scripts.compare_embedding_strategies.evaluate',return_value=validation):
                run_comparison(dataset,{'model':'model'},layouts,'validation',root/'freeze.json',root/'validation.json')
            changed=json.loads(json.dumps(dataset));changed['cases'][2]['query']='Changed after freeze'
            with self.assertRaisesRegex(ValueError,'changed'):
                run_comparison(changed,{'model':'model'},layouts,'test',root/'freeze.json',root/'test.json')
            with patch('scripts.compare_embedding_strategies.evaluate',return_value=validation),patch('scripts.compare_embedding_strategies.rag_pilot.passages',side_effect=[([], 'full', ''),([], 'windows', '')]):
                result=run_comparison(dataset,{'model':'model'},layouts,'test',root/'freeze.json',root/'test.json')
            self.assertEqual(result['selected_representation_before_test'],'full_abstract')
            with self.assertRaisesRegex(ValueError,'overwrite'):
                run_comparison(dataset,{'model':'model'},layouts,'test',root/'freeze.json',root/'test.json')
