"""Verify and document branch pilot evidence with no provider/library calls."""
import ast,gzip,hashlib,json,math,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/branch_pilot'
def read(path):return json.loads(Path(path).read_text())
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def content(response):
    texts=[''.join(c.get('text','') for c in item.get('content',[]) if c.get('type')=='output_text') for item in response.get('output',[])]
    texts=[t for t in texts if t.strip()]
    if len(texts)!=1:raise ValueError('Expected a single retained judge response')
    return json.loads(texts[0])
def cosine(a,b):return sum(x*y for x,y in zip(a,b))/(math.sqrt(sum(x*x for x in a))*math.sqrt(sum(y*y for y in b)))
def estimate(record):
    usage=record['usage'];model=record['model']
    if model=='text-embedding-3-small':return usage['total_tokens']*.02/1e6
    rate=(2.5,.25,15.) if model=='gpt-5.4-2026-03-05' else (.75,.075,4.5)
    cached=usage.get('input_tokens_details',{}).get('cached_tokens',0)
    return ((usage['input_tokens']-cached)*rate[0]+cached*rate[1]+usage['output_tokens']*rate[2])/1e6

def audit():
    manifest=read(DATA/'evidence_manifest.json');raw=(DATA/'evidence.jsonl.gz').read_bytes();assert hashlib.sha256(raw).hexdigest()==manifest['sha256']
    entries=[json.loads(line) for line in gzip.decompress(raw).decode().splitlines()];assert len(entries)==manifest['entries']
    records={e['path']:e['data'] for e in entries};protocol=read(DATA/'protocol.json');summary=read(ROOT/'reports/branch_pilot.json')
    for name,digest in protocol['hashes'].items():
        if Path(name).suffix in ('.py','.json'):
            snapshot=records['source_snapshot/'+name.replace('/','__')+'.json'];assert hashlib.sha256(snapshot['text'].encode()).hexdigest()==digest
    ledger=sorted((v for k,v in records.items() if k.startswith('ledger/')),key=lambda x:x['sequence'])
    assert all(r['status']=='completed' for r in ledger),'Unknown provider usage must remain explicit'
    grouped={};cost=0.
    for record in ledger:
        index=f"{record['sequence']:05}.json";request=records['requests/'+index];response=records['responses/'+index]
        assert hashlib.sha256(json.dumps(request['payload'],sort_keys=True).encode()).hexdigest()==record['request_sha256']
        assert response['usage']==record['usage'];amount=estimate(record);assert abs(amount-record['estimated_cost_usd'])<1e-10
        assert amount<=record['reserved_usd'];cost+=amount
        grouped.setdefault(record['run_id'],[]).append((record,request['payload'],response))
    assert cost<=protocol['budget_usd']==2
    assert abs(cost-summary['ledger']['estimated_known_cost_usd'])<1e-10
    values=[]
    for row in summary['ragas_rows']:
        if row['value'] is None:continue
        calls=grouped['ragas:'+row['id']];outputs=[content(r) for l,p,r in calls if l['endpoint']=='responses']
        metric=row['metric']
        if 'faithfulness' in metric:
            verdicts=outputs[-1]['statements'];actual=sum(bool(v['verdict']) for v in verdicts)/len(verdicts)
        elif metric=='context_precision_at_3':
            verdicts=[int(o['verdict']) for o in outputs];assert len(verdicts)<=3
            actual=sum(v*sum(verdicts[:i+1])/(i+1) for i,v in enumerate(verdicts))/(sum(verdicts)+1e-10)
        else:
            vectors=[r['data'] for l,p,r in calls if l['endpoint']=='embeddings']
            query=vectors[0][0]['embedding'];questions=[r['embedding'] for r in sorted(vectors[1],key=lambda v:v['index'])]
            actual=statistics.mean(cosine(query,v) for v in questions)*int(not all(o['noncommittal'] for o in outputs))
        assert abs(actual-row['value'])<1e-8,(row['id'],actual,row['value'])
        values.append({'id':row['id'],'recomputed':actual})
    # Compile only frozen deterministic checks. No archived model/network code executes.
    snapshot=records['source_snapshot/scripts__evaluate_complete_workflow.py.json']['text']
    nodes=[n for n in ast.parse(snapshot).body if isinstance(n,ast.FunctionDef) and n.name=='mechanical'];assert len(nodes)==1
    checked_tasks=0;bindings=0
    for task in summary['task_checks']:
        arm=task['arm'];cid=arm+'-'+task['case_id'];prefix='workflow/'+arm+'/'
        pool=records[prefix+'pools/'+cid+'.json'];out=records[prefix+'outputs/'+cid+'.json'];labels=records[prefix+'labels/'+cid+'.json']
        expected=read(DATA/'pools'/(task['case_id']+'.json'));original_labels=read(DATA/'labels'/(task['case_id']+'.json'))
        assert pool['sources']==expected['sources'] and labels==original_labels
        digest=hashlib.sha256(json.dumps(pool['sources'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        assert digest==pool['source_sha256']==out['source_sha256']==labels['source_sha256']
        allowed={s['id']:s for s in pool['sources']}
        for m in (out.get('run') or {}).get('matches',[]):
            source=allowed[m['id']];assert m['evidence_quote'] in source['description']
            assert m.get('email')==source.get('email') and m['country']==source['country']
            bridge=m.get('contribution_bridge') or {}
            if bridge.get('compatibility_quote'):assert bridge['compatibility_quote'] in source['description']
            bindings+=1
        for draft in out['drafts']:
            result=draft['result'];match=next(m for m in (out.get('run') or {}).get('matches',[]) if m['id']==draft['match_id'])
            if result['status']=='drafted':assert result['recipient']==match['email']
        base=Path('/saved')
        namespace={'RUN':base,'read':lambda path,prefix=prefix:records[prefix+str(path.relative_to(base))]}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'<frozen mechanical>','exec'),namespace)
        case=dict(read(DATA/'cases'/(task['case_id']+'.json')),id=cid);computed=namespace['mechanical'](case,out)
        for key in ('checks','component_success','source_success','retrieval_metrics'):assert task[key]==computed[key]
        checked_tasks+=1
    for branch,metrics in summary['ragas_paired'].items():
        for metric,pair in metrics.items():
            rows=[r for r in summary['ragas_rows'] if r['branch']==branch and r['metric']==metric]
            mapping={(r['arm'],r['case_id']):r for r in rows}
            common=[cid for cid in protocol['case_ids'] if all((a,cid) in mapping and mapping[a,cid]['value'] is not None for a in protocol['arms'])]
            assert common==pair['paired_cases'] and len(common)==pair['paired']
            for arm in protocol['arms']:
                actual=statistics.mean(mapping[arm,cid]['value'] for cid in common) if common else None
                assert actual==pair['means'][arm]
    completion={arm:sum(t['arm']==arm and t['execution_status']=='completed' for t in summary['task_checks']) for arm in protocol['arms']}
    examples=[]
    for record,payload,response in grouped.get('ragas:F01-market-previous-email_faithfulness',[]):
        if record['endpoint']!='responses':continue
        parsed=content(response)
        statements=parsed.get('statements',[])
        if statements and isinstance(statements[0],dict):examples=[v for v in statements if not v['verdict']][:3]
    result={'posthoc_email_judge_examples':examples,'execution_completed':completion,'archive_verified':True,'frozen_code_snapshots_verified':True,'provider_requests_usage_verified':len(ledger),
        'ragas_values_recomputed':len(values),'workflow_task_checks_recomputed':checked_tasks,'source_contact_bindings_checked':bindings,
        'cost_usd':cost,'cap_usd':2,'api_calls':0,'values':values}
    write(ROOT/'reports/branch_pilot_verification.json',result);return summary,result

def document(summary,verification):
    lines=['# Paired branch pilot: compatibility candidate versus previous release','',
        'Four previously consumed synthetic requests, with fresh previous/candidate decisions and email drafts on the same frozen planned retrieval packets. This is a small development diagnostic, not a new final benchmark, real researcher study or production accuracy estimate. No product/prompt tuning or replacement of first outcomes occurred during the pilot.',
        '', 'The previous implementation is loaded from its archived three changed modules; shared dependencies and public source/contact facts are hash-checked. Candidate request-scope context is part of its implemented contract. Generation order alternates by case. Planning, retrieval and document embeddings are not rerun. The existing source labels are reused unchanged; there is no new custom overall judge or strict 8/10 score.',
        '', '**Decision: do not promote this candidate on this pilot.** The previous version completed 4/4; the candidate completed 2/4. Both candidate failures rejected repeated proposal IDs. Only the forest request has produced outputs on both sides for paired RAGAS. Any apparently higher candidate metric is therefore a one-request observation, not general improvement. Fix duplicate-proposal handling under the existing source/compatibility gates before another quality comparison; preserve these first failures as development evidence.',
        '', '## Source fit and outreach coverage by branch','',
        '| Branch / version | Source-supported requested shortlists | Published email + draft | Supported plus email/draft | Expected source/control behaviour |','|---|---:|---:|---:|---:|']
    for branch in ('academic','market'):
        for arm in ('previous','candidate'):
            r=summary['branches'][arm][branch];n=r['requested_shortlists']
            lines.append(f"| {branch} / {arm} | {r['source_supported_shortlists']}/{n} | {r['email_and_draft']}/{n} | {r['supported_plus_email_and_draft']}/{n} | {r['expected_behaviour_passes']}/{r['cases']} |")
    completion=verification['execution_completed']
    lines+=['',f"Fresh technical completion: previous **{completion['previous']}/4**, candidate **{completion['candidate']}/4**. RAGAS means cover only produced/scored outputs and must not conceal technical failures.",'']
    for task in summary['task_checks']:
        if task['execution_status']!='completed':
            path=ROOT/'runtime/branch_pilot/workflow'/task['arm']/'outputs'/(task['arm']+'-'+task['case_id']+'.json')
            if path.exists():lines.append('- '+task['arm']+' '+task['case_id']+': '+str(read(path).get('error','Unknown execution error')))
    lines+=['','Three requests require a shortlist in each branch; the fourth requires unsupported-investor abstention and makes academia optional. No recommendation is not a perfect RAGAS score: task/source checks retain missing required answers and weak optional recommendations. Coverage is reported independently of faithfulness.',
        '', '## Actual RAGAS 0.4.4, Mini judge','',
        '| Branch | Metric | Previous paired mean | Candidate paired mean | Paired observations | Scored/applicable previous; candidate |','|---|---|---:|---:|---:|---|']
    for branch,metrics in summary['ragas_paired'].items():
        for metric,pair in metrics.items():
            means=pair['means'];format_value=lambda v:'NA' if v is None else f'{v:.3f}'
            cov=pair['coverage'];coverage='; '.join(f"{cov[a]['scored']}/{cov[a]['applicable']}" for a in ('previous','candidate'))
            lines.append(f"| {branch} | {metric} | {format_value(means['previous'])} | {format_value(means['candidate'])} | {pair['paired']} | {coverage} |")
    lines+=['', 'Paired means use identical successfully scored case IDs. Compare only within a row; missing coverage and all individual results remain in the JSON report. Separate branches and email/recommendation units are never averaged into an accuracy number.',
        '', 'Context precision uses the actual first three retrieved contexts, not only selected evidence; it is an answer-conditioned usefulness metric on that fixed prefix. The branch ranking is held constant, so changes can arise from selected-answer differences or judge randomness, not improved retrieval. Faithfulness includes full retained branch assessment evidence and labelled user research context. Email grounding includes its bound source/contact and sender details from the retained request fixture. No facts are derived from generated answers to repair references.',
        '', 'The same deterministic text adapter is used in both arms: visible generated claims, selected source quotations, contact cautions and hypotheses; copied source-reader background panels remain evidence instead of duplicating them into the answer. Relevance uses a documented branch-task projection, not the full two-branch question. Every returned optional recommendation remains eligible. These settings differ from old mixed raw-JSON RAGAS; old scores must not be treated as a paired product comparison.',
        '', '## Individual first outcomes','', '| Case | Branch | Version | Returned IDs | Source-supported shortlist | Public email/draft |','|---|---|---|---|---|']
    for s in read(DATA/'samples.json'):
        lines.append('| '+' | '.join([s['case_id'],s['branch'],s['arm'],', '.join(s['returned_ids']) or 'none',str(s['selection_metrics']['source_supported_shortlist']),str(s['public_email_and_draft'])])+' |')
    errors=[r for r in summary['ragas_rows'] if r['applicable'] and r['value'] is None]
    lines+=['', '## Errors and limits','']
    if not errors:lines.append('All applicable metric observations completed; no errors were replaced or regraded.')
    else:
        for r in errors:lines.append('- '+r['id']+': '+str(r['error']))
    lines+=['', '### Post-hoc email-judge illustration (scores unchanged)', '', 'In the first previous-version market email, RAGAS rejected a statement about the message subject because the external context does not contain that subject. It also rejected a statement that the message asks an exploratory question because the context does not contain the message wording. These retained reasons illustrate residual self-reference/intent-extraction problems even after removing answer JSON. This qualitative inspection does not establish every rejected claim is correct, and no score, input or applicability was changed.']
    for example in verification.get('posthoc_email_judge_examples',[]):
        lines.append('- Extracted statement: '+example['statement']+' Judge reason: '+example['reason'])
    lines+=['', 'The judge is Mini; Strong performs selection and originally labelled sources. Neither is human ground truth. One draw per implementation cannot separate stochastic variability from a policy change. Four source-informed consumed requests cannot establish generalisation, statistical superiority, real availability, correct PI identity, email deliverability, willingness, customer demand or market validation. A grounded but irrelevant recommendation can score high on faithfulness; appropriate abstention reduces metric coverage and must be interpreted with the task checks.',
        '', f"Estimated cumulative new cost: **${verification['cost_usd']:.6f}**, within the **$2** cap, including both fresh arms, drafts, RAGAS judges and relevance embeddings. Token-rate estimate, not an invoice. Offline audit checked {verification['provider_requests_usage_verified']} request/usage records, reconstructed {verification['ragas_values_recomputed']} RAGAS values and {verification['workflow_task_checks_recomputed']} task-check outcomes. No email client or real sending; no staging or commits. Historical final scores and the evaluated submission ZIP remain unchanged.",
        '', 'Reproduce the saved arithmetic/provenance audit without API calls: `python3 scripts/report_branch_pilot.py`. Inputs, protocol, frozen code hashes and compressed raw evidence are in `data/branch_pilot/`; full individual metric values are in `reports/branch_pilot.json`.','']
    (ROOT/'docs/branch-pilot-results.md').write_text('\n'.join(lines))

if __name__=='__main__':
    summary,result=audit();document(summary,result);print(json.dumps({k:v for k,v in result.items() if k!='values'},indent=2))
