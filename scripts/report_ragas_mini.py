"""Recompute supplementary metric arithmetic and document results without API calls."""
import argparse, gzip, hashlib, json, math, statistics, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'data/ragas_mini'

def read(path):return json.loads(Path(path).read_text())
def write(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def content(response):
    texts=[''.join(c.get('text','') for c in item.get('content',[]) if c.get('type')=='output_text') for item in response.get('output',[])]
    texts=[t for t in texts if t.strip()]
    if len(texts)!=1:raise ValueError('Expected exactly one retained model message')
    return json.loads(texts[0])
def cosine(a,b):return sum(x*y for x,y in zip(a,b))/(math.sqrt(sum(x*x for x in a))*math.sqrt(sum(y*y for y in b)))

def audit():
    archive=DATA/'evidence.jsonl.gz';manifest=read(DATA/'evidence_manifest.json')
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['sha256']
    entries=[json.loads(line) for line in gzip.decompress(archive.read_bytes()).decode().splitlines()]
    assert len(entries)==manifest['entries']
    records={e['path']:e['data'] for e in entries};summary=read(ROOT/'reports/ragas_mini_comparison.json')
    ledger=sorted((v for k,v in records.items() if k.startswith('ledger/')),key=lambda r:r['sequence'])
    assert all(r['status']=='completed' for r in ledger),'Uncertain usage retained; inspect before claiming a closed cost'
    groups={}
    for record in ledger:
        # The durable ledger writes the reservation before the provider wrapper
        # retains its payload, so retained filenames equal the 1-based sequence.
        index=f"{record['sequence']:05}.json"
        payload=records['requests/'+index]['payload']
        assert hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()==record['request_sha256']
        response=records['responses/'+index]
        assert response['usage']==record['usage']
        groups.setdefault(record['run_id'],[]).append((record,payload,response))
    audited=[]
    for row in summary['rows']:
        cid=row['case_id']
        grade=records['grades/mini/'+cid+'.json']
        assert row['custom_mini_acceptable']==grade['acceptable']
        assert row['custom_mini_strict']==(row['source_success'] and grade['acceptable'])
        for name in ('faithfulness','answer_relevancy','llm_context_precision_without_reference'):
            expected=row[name]['value']
            if expected is None:continue
            calls=groups['ragas:'+name+':'+cid]
            outputs=[content(r) for record,p,r in calls if record['endpoint']=='responses']
            if name=='faithfulness':
                verdicts=outputs[-1]['statements'];actual=sum(bool(v['verdict']) for v in verdicts)/len(verdicts)
            elif name=='llm_context_precision_without_reference':
                verdicts=[int(o['verdict']) for o in outputs]
                actual=sum(v*sum(verdicts[:i+1])/(i+1) for i,v in enumerate(verdicts))/(sum(verdicts)+1e-10)
            else:
                vectors=[r['data'] for record,p,r in calls if record['endpoint']=='embeddings']
                query=vectors[0][0]['embedding'];questions=[r['embedding'] for r in sorted(vectors[1],key=lambda x:x['index'])]
                actual=statistics.mean(cosine(query,v) for v in questions)*int(not all(o['noncommittal'] for o in outputs))
            assert abs(actual-expected)<1e-8,(cid,name,actual,expected)
            audited.append({'case_id':cid,'metric':name,'recomputed':actual})
    readable=[]
    for row in summary['rows']:
        cid=row['case_id'];record=records.get('readable_faithfulness/'+cid+'.json')
        value=None if record is None else record['value']
        if value is not None:
            calls=groups['ragas:readable_faithfulness:'+cid]
            outputs=[content(r) for record,p,r in calls if record['endpoint']=='responses']
            verdicts=outputs[-1]['statements'];actual=sum(bool(v['verdict']) for v in verdicts)/len(verdicts)
            assert abs(actual-value)<1e-8
            audited.append({'case_id':cid,'metric':'readable_faithfulness','recomputed':actual})
        readable.append({'case_id':cid,'raw_json':row['faithfulness']['value'],
            'readable':value,'status':'not_executed' if record is None else record.get('error') or ('scored' if value is not None else 'not_applicable')})
    assert sum(r['custom_mini_strict'] for r in summary['rows'])==summary['custom_mini_strict']
    assert abs(sum(r['estimated_cost_usd'] for r in ledger)-summary['ledger']['estimated_known_cost_usd'])<1e-10
    old=read(ROOT/'reports/outreach_readiness_summary.json')
    assert old['current']['strict_success']==7 and old['current']['outreach_ready']==4
    result={'archive_checksum_verified':True,'provider_payload_usage_records_verified':len(ledger),
        'metric_values_recomputed_from_raw_provider_outputs':len(audited),
        'same_model':summary['judge_model'],'original_benchmark_preserved':True,'api_calls':0,'values':audited}
    write(ROOT/'reports/ragas_mini_verification.json',result)
    if any(r['readable'] is not None for r in readable):
        values=[r['readable'] for r in readable if r['readable'] is not None]
        write(ROOT/'reports/ragas_representation_diagnostic.json',{
            'scope':'Rendering-sensitivity diagnostic in frozen order within the SAME $1 ceiling. This does not replace raw scores or constitute a new held-out product benchmark.',
            'rows':readable,'scored':sum(r['readable'] is not None for r in readable),'applicable':9,
            'mean':statistics.mean(values),
            'cumulative_cost_in_primary_ledger':True})
    return summary,result

def document(summary,audit_result):
    rows=summary['rows'];means=summary['ragas'];ledger=summary['ledger']
    lines=['# Supplementary RAGAS and custom-rubric comparison with Mini','',
        'This is a comparison of evaluation methods on unchanged saved answers, not a new product release or a fresh held-out benchmark. No application output, source, contact or original grade was replaced.','',
        '## Design','',
        '- Ten consumed current-workflow cases from the outreach-readiness study, with exactly the same requests, source packets, recommendations and drafts.',
        '- Actual RAGAS 0.4.4, using its documented legacy SingleTurnSample metrics and unchanged metric algorithms/prompts.',
        '- Both new evaluation methods use gpt-5.4-mini-2026-03-17, reasoning effort none. Response relevance uses text-embedding-3-small and the default three generated questions.',
        '- The existing custom rubric is rerun with Mini because the original 7/10 full-workflow result used a stronger judge. The original scores remain preserved.',
        '- A separate $1 ceiling covers every new physical provider attempt. Sequential execution, provider/parser retries disabled, errors and unavailable values retained.',
        '- All ten requests remain in the report. Faithfulness is not applicable to N06, which asks for essential clarification and makes no recommendation; context precision is also not applicable because its source pool is empty.',
        '- The faithfulness context includes the original canonical source pool plus a clearly labelled copy of the user-provided research abstract. Drafts legitimately state that research context; it is self-report, not independently verified truth.',
        '- No-reference context precision uses the frozen combined candidate-pool order. This is answer-conditioned context usefulness, not exhaustive recall or an isolated evaluation of scientific/market retrieval rankings.',
        '- Continuous RAGAS scores have no post-hoc pass threshold. A high faithfulness score cannot establish partner fit, availability, contact suitability or readiness.',
        '', '## Results','', '| Evaluation | Result | Meaning |','|---|---:|---|',
        '| Original stronger-judge strict workflow | 7/10 | Preserved original task-level result |',
        f"| Custom Mini judge accepts | {summary['custom_mini_acceptable']}/10 | New same-answer reviewer result |",
        f"| Custom Mini strict workflow | {summary['custom_mini_strict']}/10 | Source gate plus custom Mini acceptance |",
        f"| Custom Mini mean fidelity | {summary['custom_mini_fidelity_mean_0_to_2']:.3f}/2 | Ordinal rubric score; not identical to RAGAS faithfulness |"]
    for name in ('faithfulness','answer_relevancy','llm_context_precision_without_reference'):
        metric=means[name];value='NA' if metric['mean'] is None else f"{metric['mean']:.3f}"
        lines.append(f"| RAGAS {name} | {value} | {metric['scored']}/{metric['applicable']} applicable cases scored; {metric['errors']} errors |")
    lines+=['','## Case-level comparison','','| Case | Custom Mini accepts | Strict | Fidelity /2 | RAGAS faithfulness | RAGAS answer relevance | RAGAS no-reference context precision |','|---|---|---|---:|---:|---:|---:|']
    for row in rows:
        values=['NA' if row[name]['value'] is None else f"{row[name]['value']:.3f}" for name in ('faithfulness','answer_relevancy','llm_context_precision_without_reference')]
        lines.append('| '+' | '.join([row['case_id'],str(row['custom_mini_acceptable']),str(row['custom_mini_strict']),str(row['custom_mini_fidelity'])]+values)+' |')
    lines+=['','## Interpretation and limits','',
        'The two systems answer different questions. RAGAS faithfulness estimates the fraction of extracted answer statements supported by supplied context. The custom rubric also checks whether the requested academic and market tasks were completed, contacts were appropriate, uncertainty was handled and drafts were usable. These cannot be converted into the same accuracy number.',
        '', 'The raw RAGAS adapter serialises the same anonymous answer as the custom reviewer. Statement extraction also turns technical JSON/status fields into claims and sometimes phrases scientific content as "the answer reports ...". The NLI judge then rejects these because the source is not a transcript of the answer. Raw faithfulness therefore mixes content quality with a representation mismatch; it must not be presented as a clean hallucination rate.',
        '', 'Mini grades can themselves be wrong. Inspect retained reasons and literal critical-claim quotes before accepting a model rejection as a factual product error. For example, some Mini explanations acknowledge source support while still listing that supported statement as a critical claim. No such grade was corrected or replaced in this experiment.',
        '', 'The no-reference context metric can be over-permissive: in N01, an NTNU district-heating storage/control project labelled relevance 0 by the earlier source reviewer was accepted as useful, with Mini claiming that the single academic context also provided a relevant company. A near-perfect context-precision score is therefore not proof of excellent matching.',
        '', 'Source relevance labels come from the previous stronger model, not human experts. The requests are synthetic and already consumed. There is no independent customer validation, production accuracy estimate or measured human time saving. Generic answer-relevancy scoring may penalise an appropriate clarification or explicitly uncertain exploratory response.',
        '', '## Cost and offline verification','',
        f"Estimated new provider cost: **${ledger['estimated_known_cost_usd']:.6f}**, {ledger['physical_provider_attempts']} attempts, {ledger['unknown_or_interrupted_attempts']} uncertain attempts. This includes new custom Mini grades, raw RAGAS, query embeddings and any additional rendering diagnostic in the same ledger. No corpus embeddings were rebuilt.",
        '', f"Offline audit verified {audit_result['provider_payload_usage_records_verified']} provider records and independently recomputed {audit_result['metric_values_recomputed_from_raw_provider_outputs']} metric values from the retained raw outputs and embedding vectors.",
        '', 'Regenerate this report and audit without API calls: `python3 scripts/report_ragas_mini.py`. RAGAS and its dependencies are optional evaluation tools installed under ignored runtime/ragas_env, not application dependencies. The exact evaluation environment is retained in data/ragas_mini/environment.json.',
        '', 'Official references: [RAGAS metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/), [faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/), [context precision](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/).','']
    diagnostic=ROOT/'reports/ragas_representation_diagnostic.json'
    if diagnostic.exists():
        d=read(diagnostic)
        lines+=['## Additional representation diagnostic','',
            'After identifying the JSON metadata issue, a separate protocol fixed a deterministic rendering of unchanged user-facing text. It adds no paraphrases or factual repairs and retains the same sources. Original raw scores are preserved above. This checks sensitivity to representation; it is not a tuned replacement score.',
            '',f"Coverage: {d['scored']}/9 applicable cases; mean readable-text faithfulness {d['mean']:.3f}. "+('All applicable cases were acquired. This remains a post-primary representation diagnostic, not a new held-out result.' if d['scored']==9 else 'The cumulative $1 budget stopped acquisition in the frozen case order; unexecuted cases remain explicit. An average over this incomplete subset must not be presented as full-benchmark performance.'),
            '', '| Case | Raw JSON faithfulness | Readable-text faithfulness | Status |','|---|---:|---:|---|']
        for row in d['rows']:
            values=['NA' if row[k] is None else f"{row[k]:.3f}" for k in ('raw_json','readable')]
            lines.append('| '+' | '.join([row['case_id']]+values+[row['status']])+' |')
        lines.append('')
    (ROOT/'docs/ragas-mini-comparison.md').write_text('\n'.join(lines))

if __name__=='__main__':
    summary,result=audit();document(summary,result)
    print(json.dumps({k:v for k,v in result.items() if k!='values'},indent=2))
