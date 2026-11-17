"""Offline checks for source preservation and RAG controls, not model quality claims."""
import copy
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.prepare_rag_pilot import chunks
from scripts.openai_client import embed, normalise, request, structured_response
from scripts.rag_pilot import validate_answer, generate


class RagPilotTests(unittest.TestCase):
    def setUp(self):
        self.context=[{'id':'source-A','project_id':'A','text':'The project plans clinical validation using multimodal research cohorts.'}]
        self.answer={'status':'recommendations','summary':'A lead requires verification.',
                     'recommendations':[{'project_id':'A','relationship':'complementarity',
                      'rationale':'Investigate the stated validation plan.',
                      'evidence':[{'passage_id':'source-A','quote':'clinical validation using multimodal research cohorts'}],
                      'unknowns':['External access and willingness are unverified.']}],
                     'clarification_questions':[],'rejected_candidates':[]}

    def test_chunk_offsets_preserve_original_source_and_overlap(self):
        text='  '+ '  '.join('word'+str(i) for i in range(500))+'!'
        pieces=list(chunks(text))
        self.assertGreater(len(pieces),1)
        for start,end,part in pieces:
            self.assertEqual(part,text[start:end])
        self.assertTrue(pieces[-1][2].endswith('word499!'))
        self.assertEqual(pieces[0][2].split()[-35:],pieces[1][2].split()[:35])

    def test_valid_quote_passes_but_cross_project_reference_fails(self):
        self.assertEqual(validate_answer(self.answer,self.context),self.answer)
        altered=copy.deepcopy(self.answer)
        altered['recommendations'][0]['project_id']='B'
        with self.assertRaises(ValueError):
            validate_answer(altered,self.context)

    def test_invented_quote_and_missing_uncertainty_fail(self):
        for field,value in [('evidence',[{'passage_id':'source-A','quote':'External researchers already have unrestricted access.'}]),('unknowns',[])]:
            altered=copy.deepcopy(self.answer)
            altered['recommendations'][0][field]=value
            with self.assertRaises(ValueError):
                validate_answer(altered,self.context)

    def test_clarification_requires_questions_and_no_recommendations(self):
        altered=copy.deepcopy(self.answer);altered['status']='clarification'
        with self.assertRaises(ValueError):
            validate_answer(altered,self.context)
        altered['recommendations']=[]
        altered['clarification_questions']=['Which scientific task and capability do you need?']
        self.assertEqual(validate_answer(altered,[]),altered)

    def test_grounded_generation_allows_one_visible_correction(self):
        context=[dict(self.context[0],title='Example',source_url='https://example.org',source_updated_at='2026-01-01',participants=[])]
        bad=copy.deepcopy(self.answer);bad['recommendations'][0]['evidence'][0]['quote']='Invented unsupported evidence from nowhere.'
        replies=[(bad,{'input_tokens':10,'output_tokens':5},'test-model'),
                 (self.answer,{'input_tokens':20,'output_tokens':5},'test-model')]
        with patch('scripts.rag_pilot.structured_response',side_effect=replies) as model:
            result=generate('Need validation cohorts',context,model='test-model')
        self.assertEqual(model.call_count,2)
        self.assertIsNotNone(result['attempts'][0]['validation_error'])
        self.assertEqual(result['usage']['input_tokens'],30)
        self.assertEqual(result['answer'],self.answer)

    def test_grounded_generation_stops_after_second_invalid_answer(self):
        context=[dict(self.context[0],title='Example',source_url='https://example.org',source_updated_at='2026-01-01',participants=[])]
        bad=copy.deepcopy(self.answer);bad['recommendations'][0]['evidence'][0]['quote']='Invented unsupported evidence from nowhere.'
        with patch('scripts.rag_pilot.structured_response',return_value=(bad,{},'test-model')) as model:
            with self.assertRaises(ValueError):
                generate('Need validation cohorts',context,model='test-model')
        self.assertEqual(model.call_count,2)

    def test_vectors_reject_invalid_values_and_zero_norm(self):
        for vector in [[],[0,0],[math.nan,1],[math.inf,1]]:
            with self.assertRaises(ValueError):
                normalise(vector)

    def test_embedding_batch_order_is_restored_and_missing_rows_rejected(self):
        response={'data':[{'index':1,'embedding':[0,3]},{'index':0,'embedding':[4,0]}],
                  'usage':{'total_tokens':2},'model':'test-model'}
        with patch('scripts.openai_client.request',return_value=response):
            vectors,_,_=embed(['first document','second document'],'test-model')
            self.assertEqual(vectors,[[1,0],[0,1]])
        response['data']=response['data'][:1]
        with patch('scripts.openai_client.request',return_value=response):
            with self.assertRaises(ValueError):
                embed(['first document','second document'],'test-model')

    def test_duplicate_complete_json_messages_are_accepted_without_retry(self):
        message={'content':[{'type':'output_text','text':'{"action":"search"}'}]}
        response={'status':'completed','output':[message,message],'usage':{'input_tokens':5}}
        with patch('scripts.openai_client.request',return_value=response) as provider:
            answer,usage,_=structured_response([],{},'test')
        self.assertEqual(answer,{'action':'search'});self.assertEqual(usage,{'input_tokens':5})
        provider.assert_called_once()

    def test_conflicting_or_invalid_messages_are_never_silently_selected(self):
        for texts in [['{"a":1}','{"a":2}'],['{"a":1}{"a":1}'],['{"a":1}','broken']]:
            response={'status':'completed','output':[{'content':[{'type':'output_text','text':text}]} for text in texts]}
            with patch('scripts.openai_client.request',return_value=response):
                with self.assertRaises(ValueError):structured_response([],{},'test')

    def test_json_fragments_inside_one_message_still_parse(self):
        response={'status':'completed','output':[{'content':[{'type':'output_text','text':'{"a":'}, {'type':'output_text','text':'1}'}]}]}
        with patch('scripts.openai_client.request',return_value=response):
            self.assertEqual(structured_response([],{},'test')[0],{'a':1})

    def test_missing_credentials_stop_before_network_request(self):
        with patch.dict(os.environ,{},clear=True),patch('scripts.openai_client.load_environment'),patch('scripts.openai_client.urllib.request.build_opener') as opener:
            with self.assertRaises(RuntimeError):
                request('embeddings',{'input':['test']})
            opener.assert_not_called()


if __name__=='__main__':
    unittest.main()
