"""Offline checks for the OpenAI HTTP adapter: vectors, structured JSON parsing and credentials."""
import copy
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.openai_client import embed, normalise, request, structured_response


class RagPilotTests(unittest.TestCase):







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
