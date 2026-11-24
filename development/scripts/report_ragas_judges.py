"""Audit stronger RAGAS arithmetic and create a paired report, with no API calls."""
import gzip, hashlib, json, math, statistics
from pathlib import Path
try:
    from .report_ragas_mini import content, cosine
except ImportError:
    from report_ragas_mini import content, cosine

ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'data/ragas_judge_comparison'
METRICS=('readable_faithfulness','answer_relevancy','llm_context_precision_without_reference','faithfulness')
def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')

def audit():
    protocol=read(DATA/'protocol.json')
    for name,digest in protocol['hashes'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest, name
    archive=DATA/'evidence.jsonl.gz';manifest=read(DATA/'evidence_manifest.json')
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['sha256']
    entries=[json.loads(line) for line in gzip.decompress(archive.read_bytes()).decode().splitlines()]
    assert len(entries)==manifest['entries']
    records={e['path']:e.get('data',e.get('text')) for e in entries}
    assert records['frozen/protocol.json']==protocol
    summary=read(ROOT/'reports/ragas_judge_comparison.json')
    ledger=sorted((v for k,v in records.items() if k.startswith('ledger/')),key=lambda x:x['sequence'])
    assert all(r['status']=='completed' for r in ledger),'Uncertain provider usage; do not represent as complete'
    groups={};models={}
    for record in ledger:
        index=f"{record['sequence']:05}.json"
        request=records['requests/'+index];response=records['responses/'+index]
        assert hashlib.sha256(json.dumps(request['payload'],sort_keys=True).encode()).hexdigest()==record['request_sha256']
        assert response['usage']==record['usage']
        expected='gpt-5.4-2026-03-05' if record['endpoint']=='responses' else 'text-embedding-3-small'
        assert request['payload']['model']==expected and response['model']==expected
        models[expected]=models.get(expected,0)+1
        groups.setdefault(record['run_id'],[]).append((record,request['payload'],response))
    audited=[]
    for row in summary['rows']:
        for name in METRICS:
            expected=row[name]['strong']
            if expected is None:continue
            calls=groups['ragas:'+name+':'+row['case_id']]
            outputs=[content(response) for record,payload,response in calls if record['endpoint']=='responses']
            if 'faithfulness' in name:
                statements=outputs[-1]['statements'];actual=sum(bool(s['verdict']) for s in statements)/len(statements)
            elif 'context_precision' in name:
                verdicts=[int(o['verdict']) for o in outputs]
                actual=sum(v*sum(verdicts[:i+1])/(i+1) for i,v in enumerate(verdicts))/(sum(verdicts)+1e-10)
            else:
                vectors=[response['data'] for record,payload,response in calls if record['endpoint']=='embeddings']
                query=vectors[0][0]['embedding'];questions=[r['embedding'] for r in sorted(vectors[1],key=lambda x:x['index'])]
                actual=statistics.mean(cosine(query,v) for v in questions)*int(not all(o['noncommittal'] for o in outputs))
            assert abs(actual-expected)<1e-8,(row['case_id'],name,actual,expected)
            audited.append({'case_id':row['case_id'],'metric':name,'value':actual})
    mini=read(ROOT/'reports/ragas_mini_comparison.json');mini_rows={r['case_id']:r for r in mini['rows']}
    readable={r['case_id']:r for r in read(ROOT/'reports/ragas_representation_diagnostic.json')['rows']}
    for row in summary['rows']:
        for name in METRICS:
            old=readable[row['case_id']]['readable'] if name=='readable_faithfulness' else mini_rows[row['case_id']][name]['value']
            assert row[name]['mini']==old
    for name,stats in summary['metrics'].items():
        paired=[r[name] for r in summary['rows'] if r[name]['mini'] is not None and r[name]['strong'] is not None]
        assert len(paired)==stats['paired_cases']
        if paired:assert abs(statistics.mean(r['delta'] for r in paired)-stats['mean_paired_delta'])<1e-10
    cost=sum(r['estimated_cost_usd'] for r in ledger)
    assert abs(cost-summary['ledger']['estimated_known_cost_usd'])<1e-10 and cost<=3
    result={'all_frozen_inputs_unchanged':True,'same_mini_baseline_values':True,
        'archive_checksum_verified':True,'provider_records_verified':len(ledger),
        'response_model_counts':models,'metric_values_recomputed':len(audited),
        'known_cost_usd':cost,'api_calls_during_audit':0}
    write(ROOT/'reports/ragas_judge_verification.json',result)
    return summary,result

def document(summary,verification):
    lines=['# RAGAS: Mini versus stronger judge','',
        'This supplementary test changes the evaluation model, not the product. All ten saved requests, answers, source packets, Mini scores and original benchmark results remain unchanged.','',
        '## Frozen comparison','',
        '- Mini: gpt-5.4-mini-2026-03-17; stronger: gpt-5.4-2026-03-05.',
        '- Actual RAGAS 0.4.4. Identical adapters, metric prompts/algorithms, reasoning effort none, output caps, source order and text-embedding-3-small encoder.',
        '- Raw-JSON faithfulness is compared only with the same raw-JSON Mini inputs. Readable-text faithfulness is compared only with the already-frozen identical readable text. This avoids confounding representation and judge changes.',
        '- No new application generation, retrieval, training, contact enrichment or document embeddings. Existing custom Strong grades were reused without new paid grading.',
        '- Separate $3 ceiling; all first outcomes and errors retained; no provider/parser retries and no automatic budget increase.',
        '- Priority fixed before acquisition: readable faithfulness, answer relevancy, context precision, then raw-JSON faithfulness. Any budget stop remains explicit.',
        '- Nine recommendation cases are eligible for faithfulness/context precision; all ten for answer relevance. The clarification case remains in the dataset with explicit NA fields.',
        '', '## Paired results','',
        '| Metric and identical representation | Mini | Stronger | Difference | Paired / applicable | Errors |',
        '|---|---:|---:|---:|---:|---:|']
    names={'readable_faithfulness':'Faithfulness, readable text','faithfulness':'Faithfulness, raw JSON',
        'answer_relevancy':'Answer relevance, raw JSON','llm_context_precision_without_reference':'No-reference context precision, raw JSON'}
    for name in METRICS:
        stats=summary['metrics'][name]
        def fmt(value):return 'NA' if value is None else f'{value:.3f}'
        lines.append(f"| {names[name]} | {fmt(stats['paired_mini_mean'])} | {fmt(stats['paired_strong_mean'])} | {fmt(stats['mean_paired_delta'])} | {stats['paired_cases']}/{stats['applicable_cases']} | {stats['errors']} |")
    lines+=['','Each average above uses the exact same successfully scored cases in both arms. Missing/error cases remain in the case table; they are not silently treated as successes. Different RAGAS metrics are not interchangeable task-success percentages.','',
        '## Existing custom rubric, same answers','',
        f"Mini accepted {summary['existing_custom_rubric']['mini_accepted']}/10 and passed {summary['existing_custom_rubric']['mini_strict']}/10 strict tasks. The existing stronger reviewer accepted {summary['existing_custom_rubric']['strong_accepted']}/10 and passed {summary['existing_custom_rubric']['strong_strict']}/10 strict tasks after source-fit gates. These earlier custom grades were not rerun or replaced.",
        '', '## Case-level differences','', '| Case | Metric | Mini | Stronger | Difference | Error |','|---|---|---:|---:|---:|---|']
    for row in summary['rows']:
        for name in METRICS:
            result=row[name]
            lines.append('| '+' | '.join([row['case_id'],names[name]]+['NA' if result[k] is None else f"{result[k]:.3f}" for k in ('mini','strong','delta')]+[(result['error'] or '').replace('|','/')])+' |')
    lines+=['','## What the comparison establishes','',
        'An increase means the stronger model assigns a higher value under that metric. It does not mean the product became better: the answers did not change. A decrease can reflect stricter judgement, different statement extraction, or grader error. Without independent human labels, neither direction establishes which judge is more accurate.',
        '', 'Raw JSON faithfulness retains the known representation limitation: technical status fields can be extracted as claims, and meta-statements such as "the answer reports" may be checked against research evidence rather than against the answer itself. The readable-text comparison is more relevant to user-facing content but still has no human ground truth.',
        '', 'No-reference context precision is conditioned on the produced answer and a frozen mixed candidate pool. It is not exhaustive retrieval recall or scientific collaboration-fit accuracy. Answer relevancy uses generated-question embedding similarity; it is not a direct check that all partner-selection requirements were satisfied.',
        '', 'The sample is small, synthetic and previously consumed. Each judge has a single acquisition per case/metric; stochastic variability is not isolated. These are evaluator diagnostics, not new held-out workflow results, customer validation or proof that a higher-cost judge is automatically correct.',
        '', '## Cost and reproducibility','',
        f"New stronger-judge estimate: **${verification['known_cost_usd']:.6f}**, {verification['provider_records_verified']} physical attempts, under the separate $3 ceiling. Prior Mini cost is unchanged. Disposition: {summary['disposition']}.",
        '', f"Offline audit recomputed {verification['metric_values_recomputed']} metric values from raw retained outputs and embeddings, verified all provider payload/usage records and exact model snapshots, and checked unchanged source/sample hashes. No audit API calls.",
        '', 'Regenerate the audit and this document with `python3 scripts/report_ragas_judges.py`. The compressed archive, frozen protocol and sample inputs are in data/ragas_judge_comparison; optional package versions remain pinned under data/ragas_mini. The application does not require RAGAS.',
        '', '[Official GPT-5.4 pricing](https://developers.openai.com/api/docs/models/gpt-5.4), [RAGAS metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/).','']
    (ROOT/'docs/ragas-judge-comparison.md').write_text('\n'.join(lines))

if __name__=='__main__':
    summary,result=audit();document(summary,result);print(json.dumps(result,indent=2))
