import copy,gzip,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import contribution_matching as c,revised_discovery as r
from tests import test_guided_market as fixtures,test_academic_matching as academic_fixtures

class GroundingCalibrationTests(unittest.TestCase):
    def test_extractive_writer_rejects_invalid_or_reordered_indices(self):
        sentences=r.research_sentences('We investigate flow control. Accuracy is unproven. Find one company.')
        summary,quotes=r.research_excerpt(sentences,[0,1])
        self.assertEqual(quotes,['We investigate flow control.','Accuracy is unproven.'])
        self.assertTrue(all(q in 'We investigate flow control. Accuracy is unproven. Find one company.' for q in quotes))
        for indices in ([],[True],[3],[1,0],[0,0],[0,1,2,0],['0']):
            with self.subTest(indices=indices),self.assertRaises(ValueError):r.research_excerpt(sentences,indices)
    def test_template_ignores_hallucinated_planner_summary_and_requires_contact_source(self):
        with tempfile.TemporaryDirectory() as folder:
            helper=fixtures.GuidedMarketTests();root,rows=helper.root(folder)
            portal=r.RevisedDiscoveryPortal(root,root/'state');card=academic_fixtures.AcademicMatchingTests().card();card['evidence_quote']=card['description']
            intent=helper.intent();intent['research_summary']='Our clinical trial proved a 99% cure rate.'
            prepared={'abstract':'We investigate thermal measurements. No industrial validation has been established.','mode':'local','purpose':'collaboration','intent':intent,'candidates':[]}
            run=portal.finish(prepared,[card],{},include_academic=False)
            draft=portal.draft({'discovery_id':run['id'],'match_id':card['id'],'sender':'Demo Researcher','mode':'template'})
            self.assertNotIn('99%',draft['body']);self.assertIn(prepared['abstract'].split('. ')[1],draft['body'])
            saved=portal.load(run['id']);saved['matches'][0]['contacts']=[];portal._path(run['id']).write_text(json.dumps(saved))
            self.assertEqual(portal.draft({'discovery_id':run['id'],'match_id':card['id'],'sender':'Demo Researcher','mode':'template'})['status'],'contact_needed')
    def test_single_record_does_not_become_an_asserted_consortium(self):
        root=Path(__file__).resolve().parents[1]
        entries=[json.loads(x) for x in gzip.decompress((root/'data/duplicate_regression/evidence.jsonl.gz').read_bytes()).decode().splitlines()]
        records={e['path']:e['data'] for e in entries}
        card=next(m for m in records['outputs/v3-F03.json']['run']['matches'] if m['kind']=='academic')
        self.assertEqual(len(card['participants']),1)
        # Reconstruct the unassessed input; do not feed old generated gaps back as source facts.
        raw=next(s for s in records['pools/v3-F03.json']['sources'] if s['id']==card['id'])
        card=copy.deepcopy(card);card['gaps']=copy.deepcopy(raw['gaps'])
        proposal=copy.deepcopy(card['contribution_bridge']);need='polymer protective layers and preparation conditions'
        with patch.object(c,'assess',return_value=([proposal],{'retained_review':'fixture'})):
            cards,trace=c.academic_assess(need,[card])
        result=cards[0]
        public=' '.join([result['reason'],result['contribution_bridge']['question'],*result['gaps']])
        self.assertNotIn('consortium',public);self.assertIn('project record',public)
        self.assertIn(need,result['contribution_bridge']['question']);self.assertEqual(result['evidence_quote'],card['evidence_quote'])
    def test_inferred_compatibility_stays_in_trace_not_public_fact_section(self):
        quote='The organisation develops vacuum protective coatings.'
        card={'kind':'market','description':quote,'contribution_bridge':{'quote':quote,'requested_contribution':'Discuss processing constraints','research_need':'Polymer protective layers','question':'Does the documented process apply to polymer substrates?','limitation':'Polymer compatibility is unverified.','compatibility_explanation':'Polymer scale-up compatibility is established.'}}
        original=copy.deepcopy(card);sections=c.presentation(card)
        self.assertEqual(sections['documented_evidence'],quote)
        self.assertIn('Polymer protective layers',sections['potential_contribution'])
        self.assertIn('Does the documented process apply to polymer substrates?',sections['potential_contribution'])
        self.assertNotIn('is established',json.dumps(sections));self.assertEqual(card,original)
    def test_academic_template_does_not_invent_a_consortium_or_rewrite_quote(self):
        with tempfile.TemporaryDirectory() as folder:
            helper=fixtures.GuidedMarketTests();root,rows=helper.root(folder)
            portal=r.RevisedDiscoveryPortal(root,root/'state');card=academic_fixtures.AcademicMatchingTests().card();card['evidence_quote']=card['description']
            prepared={'abstract':'We investigate thermal measurements.','mode':'local','purpose':'collaboration','intent':helper.intent(),'candidates':[]}
            run=portal.finish(prepared,[card],{},include_academic=False)
            with patch.object(c.api,'structured_response',side_effect=AssertionError('No provider access')):
                draft=portal.draft({'discovery_id':run['id'],'match_id':card['id'],'sender':'Demo Researcher','mode':'template'})
            self.assertIn('The project objective states:',draft['body']);self.assertNotIn('consortium',draft['body'])
            self.assertIn(card['description'],draft['body']);self.assertEqual(draft['recipient'],card['email'])
            self.assertIn('not assuming',draft['body'])

if __name__=='__main__':unittest.main()
