"""No-cost regressions for delivery corrections and labelled demonstration."""
import gzip,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import contribution_matching as matching,academic_matching
from scripts.revised_discovery import RevisedDiscoveryPortal,has_published_email
ROOT=Path(__file__).resolve().parent.parent
class DeliveryTests(unittest.TestCase):
 def test_live_production_models_are_priced_without_evaluation_script_setup(self):
  import subprocess,sys
  code="from scripts.web_app import WebApplication; from scripts.evaluation_transport import RATES; import json; from pathlib import Path; model=json.loads(Path('data/matching_policy.json').read_text())['model']; assert model in RATES; assert 'gpt-5.4-mini-2026-03-17' in RATES"
  result=subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stderr)
 def test_newcastle_central_route_without_incorrect_northumbria_mapping(self):
  with tempfile.TemporaryDirectory() as folder:
   portal=RevisedDiscoveryPortal(ROOT,folder)
   contacts,_=portal._academic_contacts([{'name':'UNIVERSITY OF NEWCASTLE UPON TYNE','country':'GB'}],'environmental microfluidic particles')
   self.assertIn('engage@ncl.ac.uk',[c['value'] for c in contacts])
   self.assertTrue(all(c['institution_id']=='university:newcastle' for c in contacts))
   wrong,_=portal._academic_contacts([{'name':'UNIVERSITY OF NORTHUMBRIA AT NEWCASTLE','country':'GB'}],'environmental microfluidic particles')
   self.assertNotIn('engage@ncl.ac.uk',[c['value'] for c in wrong])
 def test_real_frozen_forest_decisions_replayed_through_changed_rules(self):
  records={r['path']:r['data'] for line in gzip.open(ROOT/'data/calibrated_check/evidence.jsonl.gz','rt') if (r:=json.loads(line))}
  original=records['outputs/C01.json']['run'];pool=records['pools/C01.json'];prepared=pool['prepared']
  for branch,expected in [('academic','academic:101116404'),('market','cordis:984682406:FI')]:
   trace=original[branch+'_trace'];cards=[s for s in pool['sources'] if s['kind']==branch]
   sources=[academic_matching.evidence(c) for c in cards] if branch=='academic' else [dict(id=c['id'],description=c['description'],public_routing_available=bool(c.get('email'))) for c in cards]
   answers=[trace['selection']]+trace['verification']
   with patch.object(matching.api,'structured_response',side_effect=[(a,{},'recorded') for a in answers]):
    result,_=matching.assess(prepared['intent'],sources,branch,request_context=prepared['abstract'])
   self.assertEqual(result[0]['id'],expected)
   self.assertIn(result[0]['quote'],next(s['description'] for s in sources if s['id']==expected))
   if branch=='market':
    self.assertFalse(result[0]['input_compatible']);self.assertIn('unverified',result[0]['limitation'])
 def test_recorded_demo_provenance_and_complete_template_drafts_without_api(self):
  blob=(ROOT/'data/contribution_release/evidence.jsonl.gz').read_bytes();archive={r['path']:r['data'] for l in gzip.decompress(blob).decode().splitlines() if (r:=json.loads(l))}
  with tempfile.TemporaryDirectory() as folder,patch.object(matching.api,'structured_response',side_effect=AssertionError('No paid calls')):
   portal=RevisedDiscoveryPortal(ROOT,folder)
   for cid in ('F01','F02'):
    fixture=json.loads((ROOT/'data/demos'/(cid+'.json')).read_text());original=archive['outputs/'+cid+'.json']['run']
    self.assertEqual(fixture['provenance']['archive_sha256'],hashlib.sha256(blob).hexdigest())
    self.assertEqual(fixture['run']['matches'],original['matches'])
    run=portal.recorded_demo({'case':cid});self.assertEqual(run['mode'],'recorded');self.assertIn('not a new AI search',run['notice']);self.assertNotEqual(run['id'],original['id'])
    for card in run['matches']:
     self.assertTrue(has_published_email(card))
     draft=portal.draft({'discovery_id':run['id'],'match_id':card['id'],'sender':'Demo Researcher','mode':'template'})
     self.assertEqual(draft['recipient'],card['email']);self.assertIn(card['evidence_quote'],draft['body'])
   with self.assertRaises(ValueError):portal.recorded_demo({'case':'../../.env'})
if __name__=='__main__':unittest.main()
