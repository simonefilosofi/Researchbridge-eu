"""Numerical correctness and training/test separation for the optional adapter."""
import copy
import unittest
from scripts.embedding_adapter import cholesky_solve, fit_adapter, transform, rank_projects, validate_splits, dot
from scripts.rag_pilot import content_key


class EmbeddingAdapterTests(unittest.TestCase):
    def test_ridge_solver_multiple_right_hand_sides(self):
        result=cholesky_solve([[2,1],[1,2]],[[3,3],[3,0]])
        for actual,expected in zip(result,[[1,2],[1,-1]]):
            for x,y in zip(actual,expected):self.assertAlmostEqual(x,y)

    def test_adapter_learns_training_direction_and_ignores_heldout_queries(self):
        cases=[{'id':'train','project_id':'A','split':'train','query':'train query'},
               {'id':'validation','project_id':'B','split':'validation','query':'not embedded'},
               {'id':'test','project_id':'C','split':'test','query':'also not embedded'}]
        queries={content_key('train query'):[1,0]}
        rows=[{'project_id':'A'},{'project_id':'B'},{'project_id':'C'}];vectors=[[0,1],[1,0],[1,0]]
        adapter=fit_adapter(cases,queries,rows,vectors,.1)
        self.assertEqual(adapter['training_case_ids'],['train'])
        self.assertGreater(dot(transform([1,0],adapter,1),[0,1]),.9)
        changed=copy.deepcopy(cases);changed[2]['query']='poisoned heldout query'
        self.assertEqual(adapter,fit_adapter(changed,queries,rows,vectors,.1))
        self.assertEqual(transform([1,0],adapter,0),[1,0])

    def test_project_overlap_is_rejected_even_with_different_query_ids(self):
        cases=[{'id':'1','project_id':'A','split':'train'},
               {'id':'2','project_id':'A','split':'validation'},
               {'id':'3','project_id':'B','split':'test'}]
        with self.assertRaises(ValueError):validate_splits(cases)

    def test_ranking_uses_best_passage_per_project(self):
        rows=[{'project_id':'A'},{'project_id':'A'},{'project_id':'B'}]
        self.assertEqual(rank_projects([1,0],rows,[[0,1],[1,0],[.8,.6]]),['A','B'])

    def test_invalid_dimensions_and_nonpositive_ridge_stop(self):
        with self.assertRaises(ValueError):dot([1,0],[1])
        with self.assertRaises(ValueError):fit_adapter([],{},[],[],0)


if __name__=='__main__':unittest.main()
