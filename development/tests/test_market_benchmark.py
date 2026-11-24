import unittest
from scripts import benchmark_market as b

class MarketBenchmarkTests(unittest.TestCase):
    def test_known_ranking_metrics_and_unjudged_handling(self):
        labels={'good':2,'partial':1,'bad':0}
        m=b.ranked_metrics(['bad','good','partial'],labels)
        self.assertAlmostEqual(m['precision_at_3'],1/3)
        self.assertEqual(m['mrr_at_3'],.5)
        self.assertEqual(m['hit_at_3'],1)
        self.assertLess(m['ndcg_at_3'],1)
        self.assertAlmostEqual(b.ranked_metrics(['good','partial','bad'],labels)['ndcg_at_3'],1)
        self.assertIsNone(b.ranked_metrics([],{'bad':0})['ndcg_at_3'])
    def test_short_lists_do_not_get_free_precision_at_three(self):
        m=b.ranked_metrics(['good'],{'good':2})
        self.assertAlmostEqual(m['precision_at_3'],1/3)
        self.assertEqual(m['returned_precision'],1)
    def test_course_distribution_and_disjoint_cases(self):
        ids=[];texts=[]
        for split in ('development','final'):
            cs=b.cases(split);self.assertEqual(len(cs),10)
            self.assertEqual([sum(c['kind']==k for c in cs) for k in ('typical','edge','attack')],[5,3,2])
            ids.extend(c['id'] for c in cs);texts.extend(c['abstract'] for c in cs)
        self.assertEqual(len(set(ids)),20);self.assertEqual(len(set(texts)),20)
    def test_blinded_answer_has_no_cost_or_architecture(self):
        out={'execution_status':'completed','status':'findings','matches':[],'draft':None,'arm':'specialists','cost':{'estimated_cost_usd':1},'seconds':5}
        public=b.public_answer(out)
        self.assertNotIn('arm',public);self.assertNotIn('cost',public);self.assertNotIn('seconds',public)
    def test_judge_contract_requires_every_answer_and_fixed_na(self):
        outputs={'A':{'matches':[],'draft':None},'B':{'matches':[{'kind':'market'}],'draft':{'body':'Draft'}}}
        schema=b.grade_schema(['A','B'],['source'],outputs,['B'])
        grades=schema['properties']['grades']
        self.assertEqual(set(grades['required']),{'A','B'})
        for d in ('answer_fidelity','contact_suitability','email_specificity'):
            self.assertEqual(grades['properties']['A']['properties']['scores']['properties'][d]['properties']['score']['type'],'null')
        self.assertEqual(grades['properties']['B']['properties']['scores']['properties']['answer_fidelity']['properties']['score']['type'],'integer')
        self.assertNotIn('A',schema['properties']['preferred_ai_answer']['enum'])

    def test_saved_label_response_is_recovered_without_paid_retry(self):
        import tempfile,json
        from pathlib import Path
        from unittest.mock import Mock,patch
        from scripts.recover_market_benchmark_labels import recover
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);description='Acme develops forestry inventory software for operational measurement workflows.'
            b.write(root/'pools/X.json',{'pool_sha256':'digest','pool':{'matches':[{'id':'m','kind':'market','description':description}]}})
            response={'status':'completed','output':[{'content':[{'type':'output_text','text':json.dumps({'labels':[{'id':'m','relevance':2,'reason':'Direct fit','source_excerpt':description+'\n\n… additional context'}]})}]}]}
            b.write(root/'responses/00001.json',response)
            ledger=Mock();ledger.records.return_value=[{'sequence':1,'run_id':'labels:X','status':'completed'}]
            with patch.object(b,'RUN',root),patch.object(b,'ledger',return_value=ledger),patch.object(b.api,'request') as request:
                result=recover('X')
            request.assert_not_called();self.assertEqual(result['labels'][0]['source_excerpt'],description)

    def test_small_sample_intervals_are_not_point_certainty(self):
        from scripts.report_market_benchmark import wilson
        self.assertAlmostEqual(wilson(0,10)[1],.27754,places=4)
        self.assertLess(wilson(10,10)[0],1)
        self.assertEqual(wilson(0,0),None)

    def test_source_packet_has_provenance_without_logo_or_rank(self):
        packet=b.source_packet({'id':'x','name':'Acme','description':'Evidence','source_url':'https://acme.eu','logo_url':'fake','score':999})
        self.assertEqual(packet['source_url'],'https://acme.eu');self.assertNotIn('score',packet);self.assertNotIn('logo_url',packet)
if __name__=='__main__':unittest.main()
