"""Offline audit/report of V3 development regression and conditional RAGAS."""
import ast,gzip,hashlib,json,statistics
from pathlib import Path
try:
    from . import report_branch_pilot as utility
except ImportError:
    import report_branch_pilot as utility
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/duplicate_regression'
read=utility.read;write=utility.write

def audit():
    protocol=read(DATA/'protocol.json');summary=read(ROOT/'reports/duplicate_regression.json');meta=read(DATA/'evidence_manifest.json');blob=(DATA/'evidence.jsonl.gz').read_bytes()
    assert hashlib.sha256(blob).hexdigest()==meta['sha256'];entries=[json.loads(x) for x in gzip.decompress(blob).decode().splitlines()];assert len(entries)==meta['entries']
    records={e['path']:e['data'] for e in entries}
    for name,digest in protocol['hashes'].items():
        if Path(name).suffix in ('.py','.json'):assert hashlib.sha256(records['source_snapshot/'+name.replace('/','__')+'.json']['text'].encode()).hexdigest()==digest
    ledger=sorted((v for k,v in records.items() if k.startswith('ledger/')),key=lambda r:r['sequence']);groups={};cost=0.
    for record in ledger:
        assert record['status']=='completed','Uncertain usage must be retained and resolved'
        seq=f"{record['sequence']:05}.json";request=records['requests/'+seq];response=records['responses/'+seq]
        assert hashlib.sha256(json.dumps(request['payload'],sort_keys=True).encode()).hexdigest()==record['request_sha256'];assert response['usage']==record['usage']
        actual=utility.estimate(record);assert abs(actual-record['estimated_cost_usd'])<1e-10 and actual<=record['reserved_usd'];cost+=actual
        groups.setdefault(record['run_id'],[]).append((record,request['payload'],response))
    assert cost<=protocol['budget_usd']==1.21
    parent=read(ROOT/'reports/branch_pilot.json');assert parent['ledger']['estimated_known_cost_usd']==protocol['parent_cost_usd']
    combined=cost+protocol['parent_cost_usd'];assert combined<=protocol['combined_ceiling_usd']==2
    assert abs(cost-summary['ledger']['estimated_known_cost_usd'])<1e-10
    snapshot=records['source_snapshot/scripts__evaluate_complete_workflow.py.json']['text'];nodes=[n for n in ast.parse(snapshot).body if isinstance(n,ast.FunctionDef) and n.name=='mechanical'];assert len(nodes)==1
    base=Path('/archived');ns={'RUN':base,'read':lambda p:records[str(p.relative_to(base))]}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<frozen source checks>','exec'),ns)
    tasks={};bound=0;duplicates=0;reviews={};support={'academic':0,'market':0}
    for identifier in protocol['observations']:
        cid='v3-'+identifier;original=identifier.removesuffix('R2');case=dict(read(DATA/'cases'/(original+'.json')),id=cid)
        pool=records['pools/'+cid+'.json'];out=records['outputs/'+cid+'.json'];labels=records['labels/'+cid+'.json'];reference=read(DATA/'pools'/(original+'.json'))
        assert pool['sources']==reference['sources'] and labels==read(DATA/'labels'/(original+'.json'))
        digest=hashlib.sha256(json.dumps(pool['sources'],sort_keys=True,ensure_ascii=False).encode()).hexdigest();assert digest==out['source_sha256']==pool['source_sha256']==labels['source_sha256']
        allowed={s['id']:s for s in pool['sources']};run=out.get('run') or {};matches=run.get('matches',[])
        for name in ('academic_trace','market_trace'):
            trace=run.get(name) or {};duplicates+=len(trace.get('discarded_duplicate_proposals',[]))
        for match in matches:
            source=allowed[match['id']];assert match['evidence_quote'] in source['description'];assert match.get('email')==source.get('email') and match['country']==source['country']
            if match.get('contribution_bridge',{}).get('compatibility_quote'):assert match['contribution_bridge']['compatibility_quote'] in source['description']
            trace=run.get('academic_trace' if match['kind']=='academic' else 'market_trace') or {}
            accepted=[v['checks'][match['id']] for v in trace.get('verification',[]) if match['id'] in v.get('checks',{})]
            assert any(c['accept'] and c['activity_supported'] and c['input_compatible'] and not c['material_gap'] and c['contribution_type'] in ('direct','complementary') for c in accepted)
            bound+=1
        for d in out['drafts']:
            if d['result']['status']=='drafted':
                match=next(m for m in matches if m['id']==d['match_id']);assert d['result']['recipient']==match['email'];assert match['evidence_quote'] in d['result']['body'] and match['source_url'] in d['result']['body']
        task=ns['mechanical'](case,out);tasks[identifier]=dict(task,id=identifier,execution_status=out['execution_status'])
        review=records['email_reviews/'+identifier+'.json'];reviews[identifier]=review
        if review['status']=='reviewed':
            responses=[utility.content(r) for l,p,r in groups['email-review:'+identifier] if l['endpoint']=='responses'];assert len(responses)==1
            raw=responses[0]
            for key in ('research_context_correct','recipient_supported','attribution_correct','critical_claims','reason'):assert raw[key]==review[key]
            bodies=[d['result'].get('body','') for d in out['drafts']]
            invalid=any(not c['exact_body_quote'] or not any(c['exact_body_quote'] in b for b in bodies) for c in review['critical_claims'])
            acceptable=all(review[k] for k in ('research_context_correct','recipient_supported','attribution_correct')) and not review['critical_claims'] and not invalid
            assert acceptable==review['acceptable'] and invalid==review['invalid_critical_quote']
        if identifier in protocol['primary']:
            for branch in support:
                ready=any(d['kind']==branch and d['result'].get('status')=='drafted' and d['result'].get('recipient') for d in out['drafts'])
                if case[branch+'_expected']=='shortlist' and task['component_success'][branch] and ready:support[branch]+=1
    primary=[tasks[i] for i in protocol['primary']];repeats=[tasks[i] for i in protocol['repeats']]
    conditions={'primary_completed':all(t['execution_status']=='completed' for t in primary),'primary_hard_checks':all(all(t['checks'].values()) for t in primary),
        'academic_supported_and_drafted':support['academic']>=3,'market_supported_and_drafted':support['market']>=2,
        'unsupported_market_abstention':tasks['F08']['component_success']['market'],'optional_academic_appropriate':tasks['F08']['component_success']['academic'],
        'repeat_completion':all(t['execution_status']=='completed' for t in repeats),'repeat_hard_checks':all(all(t['checks'].values()) for t in repeats),
        'repeat_no_source_regression':all(not tasks[t['id'].removesuffix('R2')]['component_success'][b] or t['component_success'][b] for t in repeats for b in support),
        'email_factual_review':all(r['acceptable'] for r in reviews.values())}
    assert summary['gate']['conditions']==conditions and summary['gate']['supported_and_drafted']==support and summary['gate']['passed']==all(conditions.values())
    assert all(task==tasks[task['id']] for task in summary['gate']['tasks'])
    if not summary['gate']['passed']:assert not any(k.startswith('ragas:') for k in groups),'Paid RAGAS must not run after failed gate'
    checked_values=0
    for row in summary['ragas_rows']:
        if row['value'] is None:continue
        calls=groups['ragas:'+row['id']];outputs=[utility.content(response) for l,p,response in calls if l['endpoint']=='responses'];name=row['metric']
        if 'faithfulness' in name:
            verdicts=outputs[-1]['statements'];value=sum(bool(v['verdict']) for v in verdicts)/len(verdicts)
        elif name=='context_precision_at_3':
            verdicts=[int(x['verdict']) for x in outputs];assert len(verdicts)<=3;value=sum(v*sum(verdicts[:i+1])/(i+1) for i,v in enumerate(verdicts))/(sum(verdicts)+1e-10)
        else:
            vectors=[response['data'] for l,p,response in calls if l['endpoint']=='embeddings'];query=vectors[0][0]['embedding'];questions=[v['embedding'] for v in sorted(vectors[1],key=lambda v:v['index'])]
            value=statistics.mean(utility.cosine(query,v) for v in questions)*int(not all(o['noncommittal'] for o in outputs))
        assert abs(value-row['value'])<1e-8;checked_values+=1
    if (DATA/'paired_previous.json').exists():
        previous_units={u['id']:u for u in read(ROOT/'data/branch_pilot/ragas_inputs.json')};previous_scores={r['id']:r for r in parent['ragas_rows']};pairs=read(DATA/'paired_previous.json')
        for pair in pairs:
            assert pair['previous_input']==previous_units[pair['previous_input']['id']];assert pair['previous_result']==previous_scores[pair['previous_result']['id']]
        for branch,metrics in summary['ragas'].items():
            for name,metric in metrics.items():
                matched=[]
                for pair in pairs:
                    current=next((r for r in summary['ragas_rows'] if r['id']==pair['id']),None);previous=pair['previous_result']
                    if current and current['branch']==branch and current['metric']==name and current['value'] is not None and previous['value'] is not None:matched.append((current,previous))
                assert metric['paired']==len(matched) and metric['cases']==[a['case_id'] for a,b in matched]
                if matched:assert metric['v3']==statistics.mean(a['value'] for a,b in matched) and metric['previous']==statistics.mean(b['value'] for a,b in matched)
    examples=[]
    for record,payload,response in groups.get('ragas:F01-academic-v3-recommendation_faithfulness',[]):
        if record['endpoint']!='responses':continue
        statements=utility.content(response).get('statements',[])
        if statements and isinstance(statements[0],dict):examples=[v for v in statements if not v['verdict']][:3]
    verification={'posthoc_rejected_statement_examples':examples,'archive_checksum_verified':True,'frozen_code_verified':True,'provider_payload_usage_records':len(ledger),'workflow_checks_recomputed':len(tasks),'source_and_contact_bindings':bound,'retained_matches_have_accepting_compatibility_review':True,'duplicate_proposals_normalized_in_live_runs':duplicates,'email_reviews_checked':len(reviews),'email_observations_with_model_review':sum(r['status']=='reviewed' for r in reviews.values()),'ragas_values_recomputed':checked_values,'gate_recomputed':True,'new_cost_usd':cost,'combined_cost_usd':combined,'combined_cap_usd':2,'api_calls':0}
    write(ROOT/'reports/duplicate_regression_verification.json',verification);return summary,verification

def document(summary,verification):
    gate=summary['gate'];tasks=gate['tasks'];primary=[t for t in tasks if not t['id'].endswith('R2')];repeats=[t for t in tasks if t['id'].endswith('R2')]
    lines=['# V3 duplicate-recovery development regression','',
        f"Predeclared readiness gate passed: **{gate['passed']}**. Primary completion: **{sum(t['execution_status']=='completed' for t in primary)}/4**. Separate repeat completion: **{sum(t['execution_status']=='completed' for t in repeats)}/2**.",
        '', 'Four consumed synthetic requests plus one separate repeat each of F01/F03. Fresh V3 model decisions, bounded verification and editable drafts on identical saved planner/retrieval/contact packets. This is development regression, not a new held-out benchmark or production validation. No primary answer was replaced by a repeat; failed V2 pilot and historical final scores remain preserved.',
        '', '## Branch results','', '| Measure | Previous fresh pilot | V3 primary regression |','|---|---:|---:|',
        f"| Supported academic shortlist plus published recipient/draft | 3/3 | {gate['supported_and_drafted']['academic']}/3 |",
        f"| Supported market shortlist plus published recipient/draft | 2/3 | {gate['supported_and_drafted']['market']}/3 |",'',
        'Three primary requests require a shortlist in each branch; F08 requires unsupported-investor abstention and makes academia optional. Source fit uses unchanged pre-answer model labels (relevance 2), not human ground truth. The baseline is a saved single draw, while V3 is a new draw; differences do not isolate randomness from code changes.',
        '', '## Frozen gate conditions','', '| Condition | Passed |','|---|---|']
    for key,value in gate['conditions'].items():lines.append(f'| {key} | {value} |')
    lines+=['', 'Repeated cases compare source-supported behaviour with their own primary outcome, not exact match IDs. No repeat replaces the primary score. All hard source/recipient/country/injection/approval controls remain required. Email factual reviews use Mini and literal critical-claim quotes; a malformed quoted criticism fails the gate rather than being erased. This is supplementary model review, not independent human assessment.',
        '', '## Individual outcomes','', '| Observation | Technical completion | Academic behaviour | Market behaviour | Hard checks | Email factual review |','|---|---|---|---|---|']
    for t in tasks:
        review=read(ROOT/'runtime/duplicate_regression/email_reviews'/(t['id']+'.json'))
        lines.append('| '+' | '.join([t['id'],t['execution_status'],str(t['component_success']['academic']),str(t['component_success']['market']),str(all(t['checks'].values())),('NA (no drafts)' if review['status']=='no_drafts' else str(review['acceptable']))])+' |')
        if review.get('critical_claims'):lines.append('')
    lines+=['', '## Conditional RAGAS','']
    if not gate['passed']:
        lines+=['RAGAS was **not run** because at least one predeclared gate failed. No money was spent to grade a candidate that had not met the workflow checks. Missing metrics are not zero or perfect scores. No product/prompt changes were made during this regression.']
    else:
        lines+=['The gate passed, so the predeclared F01/F03 primary outputs were evaluated with actual unchanged RAGAS 0.4.4/Mini settings: separate branch recommendation faithfulness, relevance, actual first-three context precision and email faithfulness. Repeats are excluded. Previous scores are reused from the earlier pilot; all 16 previous inputs were exactly reconstructed before new paid execution. Input samples/results are hash-bound and unchanged.',
            '', '| Branch | Metric | Previous paired mean | V3 paired mean | Paired cases |','|---|---|---:|---:|---:|']
        for branch,metrics in summary['ragas'].items():
            for name,m in metrics.items():
                fmt=lambda x:'NA' if x is None else f'{x:.3f}'
                lines.append(f"| {branch} | {name} | {fmt(m['previous'])} | {fmt(m['v3'])} | {m['paired']} |")
        lines+=['', 'Paired means use identical scored cases; branch and recommendation/email values are not averaged into accuracy. The original ranking is held constant; context-precision differences reflect produced answers or judge variability, not new retrieval quality. Generic QA metrics can penalise appropriate uncertainty, and email faithfulness can mistake statements about a draft for externally sourced facts. Full individual outcomes/errors remain in the JSON report.']
    lines+=['', '## Decision after the small comparison','', 'The functional recovery is supported by 4/4 primary and 2/2 repeat completions; one duplicate was actually normalized in a live repeat while independent verification remained required. Source-labelled market coverage increased on this small consumed set, while academic coverage matched the previous pilot. This does not prove general scientific matching accuracy.', '', 'Do not buy a full RAGAS rerun yet. Recommendation faithfulness decreased in both branches on the two paired cases, email faithfulness increased, and relevance/context precision were mixed. The predeclared workflow gate passed, but the small RAGAS study does not establish an overall grounding improvement. Keep task success and metric scores separate; do not select only favourable metrics or replace earlier outcomes.', '', 'Next diagnosis should inspect factual premises in the proposed contribution bridge and distinguish source-stated facts from hypothesised transfer and exploratory questions. Retain factual checks within hypotheses; do not exclude unsupported assertions merely to raise a score. Some RAGAS statement extractions also treat a question about potential transfer as an externally verifiable factual claim. These are limits to investigate, not a reason to erase low scores.']
    for example in verification.get('posthoc_rejected_statement_examples',[]):
        lines.append('- Post-hoc retained extraction: '+example['statement']+' Judge reason: '+example['reason'])
    lines+=['', '## Interpretation and cost','',
        'No new overall strict-task score, statistical superiority, researcher satisfaction, human time saving, customer demand, PI identity, live activity, access, investment interest or email deliverability is established. A small consumed convenience sample cannot guarantee generalisation. The previous evaluated release remains the presentation reference unless a separately frozen fresh evaluation supports a change.',
        '', f"New cost estimate: **${verification['new_cost_usd']:.6f}** within $1.21. With prior pilot **${summary['parent_cost_usd']:.6f}**, combined **${verification['combined_cost_usd']:.6f}**, below the original **$2** cap. Includes all new generation, drafts, supplementary reviews and any conditional RAGAS/metric embeddings. No document vectors rebuilt, real sending, email-client opening, staging or commits. Token-rate estimate, not invoice.",
        '', f"Offline audit verified {verification['provider_payload_usage_records']} request/usage records, reconstructed six workflow outcomes and the full gate, checked six review-status records ({verification['email_observations_with_model_review']} with actual model review) and {verification['ragas_values_recomputed']} new RAGAS values. No audit API calls.",
        '', 'Reproduce without spending: `python3 scripts/report_duplicate_regression.py`. Frozen protocol/inputs and compressed raw evidence are in `data/duplicate_regression/`; results are in `reports/duplicate_regression.json`.','']
    (ROOT/'docs/duplicate-regression-results.md').write_text('\n'.join(lines))

if __name__=='__main__':
    summary,verification=audit();document(summary,verification);print(json.dumps(verification,indent=2))
