"""Paired development check: unchanged four requests/pools, refreshed contacts, extractive emails.

prepare/offline are free. Paid run requires a separately authorised explicit budget.
Historical evidence/results are never overwritten. No email is sent.
"""
import argparse,asyncio,copy,gzip,hashlib,importlib.metadata,json,statistics,tempfile
from pathlib import Path
from unittest.mock import patch
try:
 from . import evaluate_calibrated_check as shared,prepare_branch_evaluation as prep,report_branch_pilot as util
except ImportError:
 import evaluate_calibrated_check as shared,prepare_branch_evaluation as prep,report_branch_pilot as util
ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'data/extractive_revision';RUN=ROOT/'runtime/extractive_revision'
read=prep.load;write=prep.save

def original():
 blob=(ROOT/'data/calibrated_check/evidence.jsonl.gz').read_bytes();meta=read(ROOT/'data/calibrated_check/evidence_manifest.json')
 assert hashlib.sha256(blob).hexdigest()==meta['sha256']
 return {r['path']:r['data'] for line in gzip.decompress(blob).decode().splitlines() if (r:=json.loads(line))}

def configure():
 shared.DATA=DATA;shared.RUN=RUN;shared.workflow.RUN=RUN

def prepare():
 if (DATA/'protocol.json').exists():return checked()
 configure();records=original();portal=shared.p.revised_discovery.RevisedDiscoveryPortal(ROOT,RUN/'preparation');changes=[]
 write(DATA/'cases.json',read(ROOT/'data/calibrated_check/cases.json'));write(DATA/'resolved_cases.json',read(ROOT/'data/calibrated_check/resolved_cases.json'));write(DATA/'sender.json',read(ROOT/'data/calibrated_check/sender.json'))
 for case in read(DATA/'resolved_cases.json'):
  cid=case['id'];pool=copy.deepcopy(records['pools/'+cid+'.json'])
  with patch.object(shared.p.academic_matching,'retrieve',return_value=copy.deepcopy(pool['academic_retrieval'])):
   academic=[] if pool['prepared']['intent']['clarify'] else portal.academic_cards(pool['prepared'],assess=False)
  market,_=portal.market_cards(pool['prepared'],assessment=False,limit=12)
  sources=[dict(shared.workflow.packet(c),institution_role=c.get('institution_role'),institution_source_name=c.get('institution_source_name')) for c in academic+market]
  old={s['id']:s for s in pool['sources']};assert set(old)=={s['id'] for s in sources}
  for s in sources:
   assert s['description']==old[s['id']]['description'],'Scientific/organisation descriptions must stay fixed'
   if any(s.get(k)!=old[s['id']].get(k) for k in ('contacts','email','name','institution_role')):changes.append({'case_id':cid,'source_id':s['id'],'old_email':old[s['id']].get('email'),'new_email':s.get('email'),'old_name':old[s['id']]['name'],'new_name':s['name']})
  pool.update(sources=sources,source_sha256=shared.workflow.digest(sources),contact_refresh_at=shared.workflow.now())
  labels=copy.deepcopy(records['labels/'+cid+'.json']);labels.update(source_sha256=pool['source_sha256'],retained_source_only_labels=True,scope='Original pre-answer project/organisation-description labels reused; descriptions and requests unchanged. Contact refresh is separately recorded. Not human truth.')
  write(RUN/'pools'/(cid+'.json'),pool);write(RUN/'labels'/(cid+'.json'),labels)
 files=list(shared.p.FILES)+['scripts/evaluate_extractive_revision.py','scripts/academic_matching.py','data/extractive_revision/cases.json','data/extractive_revision/resolved_cases.json','data/extractive_revision/sender.json','data/calibrated_check/evidence_manifest.json']
 # Freeze generated evaluation packets as well as application code before any new answer.
 files+= [str(p.relative_to(ROOT)) for p in sorted((RUN/'pools').glob('*.json'))]+[str(p.relative_to(ROOT)) for p in sorted((RUN/'labels').glob('*.json'))]
 protocol={'created_at':shared.workflow.now(),'scope':'Paired DEVELOPMENT diagnostic on four previously consumed synthetic requests. Same cached actual retrieval and descriptions; current source-backed contacts, fresh current-model decisions and extractive writer. Not an unseen test or a new historical 8/10 strict score.','proposed_additional_ceiling_usd':.60,'previous_series_cost_usd':read(ROOT/'reports/delivery_live_check.json')['combined_cost_usd'],'paid_execution_authorised':False,'source_labels':'Original source-only labels reused before answers; no scientific descriptions or requests changed. No label-based filtering/reranking.','contact_changes':changes,'metrics':'Same RAGAS 0.4.4 Mini snapshot, unchanged metric prompts/strictness3/embedding model and branch adapter. Recommendation faithfulness, answer relevancy, first-three eligible context precision and email faithfulness; all outputs, NA and failures retained. Do not modify retrieved ordering to increase scores.','budget':'No paid execution before separate user authorisation; no automatic ceiling increases or uncertain retries.','comparison':'Prior recorded scores remain as observed, candidate evaluated once. No improvement guarantee. Retrieval itself is unchanged; answer-conditioned context precision may move without better retrieval.','hashes':{n:prep.sha(ROOT/n) for n in sorted(set(files))}}
 write(DATA/'protocol.json',protocol)
 for n in protocol['hashes']:
  if Path(n).suffix in ('.py','.json'):write(RUN/'source_snapshot'/(n.replace('/','__')+'.json'),{'path':n,'text':(ROOT/n).read_text()})
 return protocol

def checked():
 protocol=read(DATA/'protocol.json')
 for n,digest in protocol['hashes'].items():assert prep.sha(ROOT/n)==digest,'Frozen revision changed: '+n
 return protocol

def offline():
 configure();prepare();records=original();rows=[]
 with tempfile.TemporaryDirectory() as folder:
  portal=shared.p.revised_discovery.RevisedDiscoveryPortal(ROOT,folder)
  for case in read(DATA/'resolved_cases.json'):
   cid=case['id'];pool=read(RUN/'pools'/(cid+'.json'));previous=records['outputs/'+cid+'.json']['run']
   def fixed_decision(messages,*args,**kwargs):
    payload=json.loads(messages[1]['content']);kind=payload.get('source_kind') or ('academic' if 'academic_need' in str(payload.get('need','')) else None)
    # Selection payload has source_kind; verification carries proposals instead.
    if 'proposals' in payload:
     mid=payload['proposals'][0]['proposal']['id'];kind='academic' if mid.startswith('academic:') else 'market';ids={x['proposal']['id'] for x in payload['proposals']}
     trace=previous[kind+'_trace'];answer=next(v for v in trace['verification'] if set(v['checks'])==ids)
    else:answer=previous[kind+'_trace']['selection']
    return copy.deepcopy(answer),{},'replayed historical decision — not a new model call'
   with patch.object(shared.p.api,'structured_response',side_effect=fixed_decision),patch.object(shared.p.academic_matching,'retrieve',return_value=copy.deepcopy(pool['academic_retrieval'])):
    market,trace=portal.market_cards(pool['prepared']);run=portal.finish(pool['prepared'],market,trace,include_academic=True)
   drafts=[]
   for m in run['matches']:
    draft=portal.draft({'discovery_id':run['id'],'match_id':m['id'],**read(DATA/'sender.json'),'mode':'template'})
    if draft['status']=='drafted':
     assert draft['recipient']==m['email'] and m['evidence_quote'] in draft['body'];assert all(q in case['abstract'] for q in draft['research_quotes'])
    drafts.append({'kind':m['kind'],'match_id':m['id'],'result':draft})
   out={'execution_status':'completed','source_sha256':pool['source_sha256'],'run':run,'drafts':drafts};write(DATA/'offline_outputs'/(cid+'.json'),out)
   for branch in ('academic','market'):
    sample=prep.build_sample(case,out,pool,read(RUN/'labels'/(cid+'.json'))['labels'],branch,'fixed_decision_replay',sender_context=read(DATA/'sender.json'))
    rows.append({'case_id':cid,'branch':branch,'expected':case[branch+'_expected'],'returned_ids':sample['returned_ids'],'supported':sample['selection_metrics']['source_supported_shortlist'],'published_email_and_template':sample['public_email_and_draft']})
 report={'scope':'OFFLINE FIXED-DECISION REPLAY, not a fresh live-model benchmark or RAGAS evaluation. Old selector/verifier replies reused; current rules/contact mappings and source-bound template writer executed. No API calls.','rows':rows,'api_calls':0,'new_cost_usd':0}
 write(ROOT/'reports/extractive_revision_offline.json',report);return report

def ledger(cap):
 shared.api.load_environment();provider=shared.api.request
 def retain(endpoint,payload,timeout=90):
  seq=len(list((RUN/'ledger').glob('*.json')));write(RUN/'requests'/f'{seq:05}.json',{'endpoint':endpoint,'payload':payload})
  response=provider(endpoint,payload,timeout=timeout);write(RUN/'responses'/f'{seq:05}.json',response);return response
 return shared.transport.PaidLedger(RUN/'ledger',cap,retain)

def report(paid,error=None):
 tasks=read(RUN/'task_checks.json') if (RUN/'task_checks.json').exists() else [];units=read(DATA/'ragas_inputs.json') if (DATA/'ragas_inputs.json').exists() else [];rows=[]
 for u in units:
  path=RUN/'ragas'/(u['id']+'.json');rows.append(read(path) if path.exists() else {k:v for k,v in u.items() if k!='sample'}|{'value':None,'error':'Not executed'})
 before=read(ROOT/'reports/calibrated_check.json');branches={}
 for branch in ('academic','market'):
  metrics={}
  for name in ('recommendation_faithfulness','answer_relevancy','context_precision_top3_eligible','email_faithfulness'):
   selected=[r for r in rows if r['branch']==branch and r['metric']==name];values=[r['value'] for r in selected if r['value'] is not None]
   metrics[name]={'previous':before['branches'][branch]['metrics'][name]['mean'],'candidate':statistics.mean(values) if values else None,'scored':len(values),'applicable':sum(r['applicable'] for r in selected)}
  branches[branch]={'source_control_passes':sum(t['component_success'][branch] for t in tasks),'metrics':metrics}
 summary={'scope':checked()['scope'],'error':error,'halt_reason':paid.halt_reason,'technical_completed':sum(t['execution_status']=='completed' for t in tasks),'planned_cases':4,'branches':branches,'task_checks':tasks,'ragas_rows':rows,'ledger':paid.summary(),'previous_series_cost_usd':checked()['previous_series_cost_usd'],'combined_cost_usd':checked()['previous_series_cost_usd']+paid.summary()['estimated_known_cost_usd']}
 write(ROOT/'reports/extractive_revision.json',summary)
 entries=[{'path':str(p.relative_to(RUN)),'data':read(p)} for p in sorted(RUN.rglob('*.json')) if 'app_state' not in p.parts and 'preparation' not in p.parts]
 blob=gzip.compress(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode(),mtime=0);(DATA/'evidence.jsonl.gz').write_bytes(blob);write(DATA/'evidence_manifest.json',{'sha256':hashlib.sha256(blob).hexdigest(),'entries':len(entries),'contains_credentials':False})
 return summary

async def run(cap):
 configure();protocol=checked();assert 0<cap<=protocol['proposed_additional_ceiling_usd'];assert importlib.metadata.version('ragas')=='0.4.4'
 write(DATA/'budget_authorisation.json',{'recorded_at':shared.workflow.now(),'additional_cap_usd':cap,'basis':'Separate explicit user budget authorisation required before invoking --authorised-budget-usd.'})
 paid=ledger(cap);error=None
 try:shared.generate(paid);await shared.score(paid)
 except Exception as exc:error=type(exc).__name__+': '+str(exc)
 return report(paid,error)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['prepare','offline','run']);parser.add_argument('--authorised-budget-usd',type=float);args=parser.parse_args()
 if args.action=='run':
  if args.authorised_budget_usd is None:parser.error('Paid execution requires a separately authorised explicit USD budget.')
  result=asyncio.run(run(args.authorised_budget_usd))
 else:result=prepare() if args.action=='prepare' else offline()
 print(json.dumps(result,indent=2,ensure_ascii=False))
