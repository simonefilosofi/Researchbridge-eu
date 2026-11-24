"""Offline audit and readable paired-development report. Never calls a model."""
import ast,gzip,hashlib,json,statistics
from pathlib import Path
try:
 from . import report_branch_pilot as util
except ImportError:
 import report_branch_pilot as util
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/extractive_revision'
read=util.read;write=util.write

def audit(persist=True):
 protocol=read(DATA/'protocol.json');summary=read(ROOT/'reports/extractive_revision.json');meta=read(DATA/'evidence_manifest.json');blob=(DATA/'evidence.jsonl.gz').read_bytes()
 assert hashlib.sha256(blob).hexdigest()==meta['sha256'];entries=[json.loads(l) for l in gzip.decompress(blob).decode().splitlines()];assert len(entries)==meta['entries'];records={r['path']:r['data'] for r in entries};assert len(records)==len(entries)
 for name,digest in protocol['hashes'].items():
  if Path(name).suffix in ('.py','.json'):assert hashlib.sha256(records['source_snapshot/'+name.replace('/','__')+'.json']['text'].encode()).hexdigest()==digest,name
 ls=sorted((r for k,r in records.items() if k.startswith('ledger/')),key=lambda r:r['sequence']);groups={};cost=0
 for l in ls:
  assert l['status']=='completed','Uncertain usage must be reconciled, never hidden'
  seq=f"{l['sequence']:05}.json";request=records['requests/'+seq];response=records['responses/'+seq]
  assert hashlib.sha256(json.dumps(request['payload'],sort_keys=True).encode()).hexdigest()==l['request_sha256'];assert response['usage']==l['usage']
  actual=util.estimate(l);assert abs(actual-l['estimated_cost_usd'])<1e-10 and actual<=l['reserved_usd'];cost+=actual
  groups.setdefault(l['run_id'],[]).append((l,request['payload'],response))
 assert abs(cost-summary['ledger']['estimated_known_cost_usd'])<1e-10
 auth=read(DATA/'budget_authorisation.json');assert cost<=auth['additional_cap_usd']<=protocol['proposed_additional_ceiling_usd']==.6
 assert abs(summary['combined_cost_usd']-cost-protocol['previous_series_cost_usd'])<1e-10
 original=ROOT/'data/calibrated_check/evidence.jsonl.gz';before_meta=read(ROOT/'data/calibrated_check/evidence_manifest.json');raw=original.read_bytes();assert hashlib.sha256(raw).hexdigest()==before_meta['sha256'];before={r['path']:r['data'] for line in gzip.decompress(raw).decode().splitlines() if (r:=json.loads(line))}
 source=records['source_snapshot/scripts__evaluate_complete_workflow.py.json']['text'];nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='mechanical'];assert len(nodes)==1
 base=Path('/saved');ns={'RUN':base,'read':lambda p:records[str(p.relative_to(base))]};exec(compile(ast.Module(body=nodes,type_ignores=[]),'<frozen mechanical checks>','exec'),ns)
 cases=read(DATA/'resolved_cases.json');details=[];email_bindings=0;checks=0
 for case in cases:
  cid=case['id'];path='outputs/'+cid+'.json'
  if path not in records:continue
  pool=records['pools/'+cid+'.json'];old=before['pools/'+cid+'.json'];labels=records['labels/'+cid+'.json'];out=records[path]
  assert case['abstract']==old['case']['abstract'];old_sources={s['id']:s for s in old['sources']};assert set(old_sources)=={s['id'] for s in pool['sources']}
  assert all(s['description']==old_sources[s['id']]['description'] for s in pool['sources']);assert pool['academic_retrieval']==old['academic_retrieval'] and pool['prepared']==old['prepared']
  assert labels['labels']==before['labels/'+cid+'.json']['labels'];assert out['source_sha256']==pool['source_sha256']==labels['source_sha256'];assert hashlib.sha256(json.dumps(pool['sources'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()==pool['source_sha256']
  actual=ns['mechanical'](case,out);stored=next(t for t in summary['task_checks'] if t['case_id']==cid)
  for key in actual:assert stored[key]==actual[key]
  checks+=1;run=out.get('run') or {};byid={s['id']:s for s in pool['sources']}
  for d in out['drafts']:
   m=next(m for m in run['matches'] if m['id']==d['match_id']);r=d['result']
   if r.get('status')=='drafted':
    assert r['recipient']==m['email']==byid[m['id']]['email'];assert m['evidence_quote'] in r['body'] and m['evidence_quote'] in byid[m['id']]['description'];assert r.get('research_quotes') and all(q in case['abstract'] and q in r['body'] for q in r['research_quotes']);email_bindings+=1
  for branch in ('academic','market'):
   matches=[m for m in run.get('matches',[]) if m['kind']==branch];fit=bool(matches) and sum(labels['labels'][m['id']]['relevance']==2 for m in matches)/len(matches)>=2/3
   ready=fit and all(m.get('email') and any(d['match_id']==m['id'] and d['result'].get('status')=='drafted' for d in out['drafts']) for m in matches)
   details.append({'case_id':cid,'branch':branch,'expected':case[branch+'_expected'],'source_control_pass':actual['component_success'][branch],'source_supported_shortlist':fit,'supported_with_email_and_draft':ready if case[branch+'_expected']=='shortlist' else None,'returned_ids':[m['id'] for m in matches]})
 counted=0
 for row in summary['ragas_rows']:
  if row['value'] is None:continue
  calls=groups['ragas:'+row['id']];outputs=[util.content(r) for l,p,r in calls if l['endpoint']=='responses'];name=row['metric']
  if 'faithfulness' in name:
   verdicts=outputs[-1]['statements'];actual=sum(bool(v['verdict']) for v in verdicts)/len(verdicts)
  elif 'context_precision' in name:
   verdicts=[int(o['verdict']) for o in outputs];actual=sum(v*sum(verdicts[:i+1])/(i+1) for i,v in enumerate(verdicts))/(sum(verdicts)+1e-10)
  else:
   vectors=[r['data'] for l,p,r in calls if l['endpoint']=='embeddings'];query=vectors[0][0]['embedding'];questions=[r['embedding'] for r in sorted(vectors[1],key=lambda v:v['index'])];actual=statistics.mean(util.cosine(query,v) for v in questions)*int(not all(o['noncommittal'] for o in outputs))
  assert abs(actual-row['value'])<1e-8;counted+=1
 for branch,b in summary['branches'].items():
  assert b['source_control_passes']==sum(t['component_success'][branch] for t in summary['task_checks'])
  for name,m in b['metrics'].items():
   values=[r['value'] for r in summary['ragas_rows'] if r['branch']==branch and r['metric']==name and r['value'] is not None];assert m['scored']==len(values) and m['candidate']==(statistics.mean(values) if values else None)
 review_flags=[]
 for case in cases:
  review=records.get('reviews/'+case['id']+'.json',{})
  for claim in review.get('critical_claims',[]):
   reason=claim.get('evidence_gap','').lower()
   if reason.startswith('supported by') or 'not a claim' in reason or 'not a supported factual claim' in reason:
    review_flags.append({'case_id':case['id'],'flag':'Critical-claim entry describes supported evidence or an explicitly non-factual question; needs adjudication. Raw negative grade retained.','exact_body_quote':claim.get('exact_body_quote'),'original_reason':claim.get('evidence_gap')})
 verification={'archive_verified':True,'frozen_inputs_and_code_verified':True,'unchanged_requests_retrieval_descriptions_and_labels':True,'provider_records_verified':len(ls),'workflow_checks_recomputed':checks,'ragas_values_recomputed':counted,'extractive_email_source_bindings_checked':email_bindings,'new_cost_usd':cost,'additional_cap_usd':auth['additional_cap_usd'],'supplementary_review_flags':review_flags,'api_calls_for_audit':0}
 if persist:
  write(ROOT/'reports/extractive_revision_verification.json',verification);write(ROOT/'reports/extractive_revision_branches.json',details);document(summary,details,verification,records)
 return verification

def document(summary,details,v,records):
 before=read(ROOT/'reports/calibrated_check.json');lines=['# Extractive revision — paired development results','', 'Four previously consumed synthetic requests, unchanged cached retrieval and capability descriptions; original pre-answer source-only model labels reused, public contact metadata refreshed. Fresh current selector/verifier and extractive writer outputs, Mini factual review and actual unchanged RAGAS 0.4.4 metrics. This is a development comparison, not an unseen test, human validation or a replacement for the historical 8/10 strict benchmark.','',f"Technical completion: {summary['technical_completed']}/4. Evaluation error: {summary.get('error') or 'none'}. Budget stop: {summary.get('halt_reason') or 'none'}.",'','| Branch | Metric | Previous | Candidate | Scored/applicable |','|---|---|---:|---:|---:|']
 for branch,b in summary['branches'].items():
  for name,m in b['metrics'].items():
   candidate='NA' if m['candidate'] is None else f"{m['candidate']:.3f}";previous='NA' if m['previous'] is None else f"{m['previous']:.3f}";lines.append(f"| {branch} | {name} | {previous} | {candidate} | {m['scored']}/{m['applicable']} |")
 lines+=['','## Source-backed contact and draft readiness','','| Branch | Previous | Candidate |','|---|---:|---:|']
 old=read(ROOT/'reports/calibrated_check_branches.json')
 for b in ('academic','market'):
  current=[d for d in details if d['branch']==b and d['expected']=='shortlist'];previous=[d for d in old if d['branch']==b and d['expected']=='shortlist'];lines.append(f"| {b} | {sum(bool(d['required_ready']) for d in previous)}/{len(previous)} | {sum(bool(d['supported_with_email_and_draft']) for d in current)}/{len(current)} |")
 lines+=['','## Per-case outcomes','','| Case | Branch | Expected | Source/control pass | Supported + email/draft | IDs |','|---|---|---|---|---|---|']
 for d in details:lines.append('| '+' | '.join(str(d[k]) for k in ('case_id','branch','expected','source_control_pass','supported_with_email_and_draft','returned_ids'))+' |')
 lines+=['','## Factual reviews','']
 for case in read(DATA/'resolved_cases.json'):
  review=records.get('reviews/'+case['id']+'.json',{});lines.append(case['id']+': '+json.dumps(review,ensure_ascii=False))
 lines+=['','## Supplementary factual-judge consistency','', 'The raw negative factual-review grades are retained. Some critical-claim entries explicitly say the quoted statement is supported or is a question rather than an assertion. These contradictions require adjudication; no automatic score correction, favourable rerun or human-validation claim is made. Flags: '+json.dumps(v['supplementary_review_flags'],ensure_ascii=False)]
 lines+=['','## Email metric-fit diagnostic','', 'The market email mean declined; this is not hidden. Fluigent C02 improved from 0.727 to 0.789, OrganoClick C03 declined from 0.650 to 0.348, and the newly generated Arbonaut C01 email scored 0.316 (no previous email). Thus the lower mean is not solely a denominator effect. In the retained verdicts, the generic faithfulness judge also penalises communication acts: the C01 greeting is unsupported because no greeting text appears in the context; its new subject line and several exploratory questions/referral requests are also penalised for not being stated in the source. This demonstrates a task-fit concern for judging outreach as source-grounded question answering; it does not prove all low verdicts are wrong or remove the narrow packaging-company relevance concern. The raw scores remain unchanged. Separate diagnostics: `reports/extractive_revision_email_pairs.json` and `extractive_revision_email_diagnostic.json`. Exact source/research/recipient bindings were independently recomputed for all six emails without model calls.']
 lines+=['','## Limits and reproducibility','', 'All first outputs, provider/parser errors, missing values and NA are retained. No metric prompts, thresholds or zero values were changed. Context precision is answer-conditioned: retrieval ordering did not change. Readiness uses source-only model relevance labels and does not establish useful actual collaboration, investigator availability, email deliverability or market demand. The packaging-film company fit remains a matter for expert review; model agreement is not proof. Prior and candidate output sets can have different scored denominators because a previous missing result is now returned. This is not a paired per-output statistical significance test.', '', f"Known new cost: ${v['new_cost_usd']:.6f}, additional cap ${v['additional_cap_usd']:.2f}. Offline audit verified {v['provider_records_verified']} provider records and recomputed {v['ragas_values_recomputed']} actual RAGAS values, with zero API calls.", '', 'Files: `reports/extractive_revision.json`, `extractive_revision_branches.json`, `extractive_revision_verification.json`; protocol, frozen inputs, actual RAGAS inputs and evidence archive in `data/extractive_revision/`. Historical originals remain unchanged.']
 (ROOT/'docs/extractive-revision-results.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':print(json.dumps(audit(),indent=2))
