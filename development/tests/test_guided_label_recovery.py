import json,unittest
from unittest.mock import Mock,patch
from scripts import recover_guided_market_labels as r

class LabelRecoveryTests(unittest.TestCase):
    def packet(self,excerpt,source):
        answer={'labels':[{'id':'org:1','relevance':2,'reason':'Documented sensor activity.','source_excerpt':excerpt}]}
        response={'status':'completed','output':[{'content':[{'type':'output_text','text':json.dumps(answer)}]}]}
        pool={'pool_sha256':'frozen-source-hash','pool':{'matches':[{'id':'org:1','kind':'market','description':source}]}}
        ledger=Mock();ledger.records.return_value=[{'run_id':'labels:CASE','sequence':0,'status':'completed'}]
        return response,pool,ledger
    def test_copy_recovery_preserves_first_score_and_literal_source(self):
        source='AP Sensing bietet Ihnen die ideale Lösung mit ortsverteilter faseroptischer Temperaturmessung (Distributed Temperature Sensing, DTS) und ortsverteilter Akustiksensorik.'
        excerpt=source.replace(' und ',' and ')
        response,pool,ledger=self.packet(excerpt,source)
        with patch.object(r.b,'ledger',return_value=ledger),patch.object(r.b,'read',side_effect=[response,pool]),patch.object(r.b,'write') as write:
            r.recover('CASE')
        saved=write.call_args.args[1]['labels'][0]
        self.assertEqual(saved['relevance'],2);self.assertEqual(saved['source_excerpt_original'],excerpt)
        self.assertIn(saved['source_excerpt'],source);self.assertTrue(saved['excerpt_exact'])
    def test_fabricated_positive_excerpt_still_fails_closed(self):
        response,pool,ledger=self.packet('This organisation has agreed to fund our entire research project.','The company manufactures temperature sensors for industrial equipment.')
        with patch.object(r.b,'ledger',return_value=ledger),patch.object(r.b,'read',side_effect=[response,pool]),patch.object(r.b,'write') as write:
            with self.assertRaises(ValueError):r.recover('CASE')
        write.assert_not_called()

if __name__=='__main__':unittest.main()
