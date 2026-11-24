"""Offline audit of the resource-adjusted stronger RAGAS follow-up."""
import gzip, hashlib, json, statistics
from pathlib import Path
try:
    from .report_ragas_mini import content,cosine
except ImportError:
    from report_ragas_mini import content,cosine
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/ragas_strong_comparison'
NAMES={'readable_faithfulness':'Faithfulness, readable text','answer_relevancy':'Answer relevance, raw JSON',
    'llm_context_precision_without_reference':'No-reference context precision, raw JSON'}
def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')

def audit():
    protocol=read(DATA/'protocol.json')
    for p,digest in protocol['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==digest,p
    manifest=read(DATA/'evidence_manifest.json');archive=DATA/'evidence.jsonl.gz'
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['sha256']
    entries=[json.loads(line) for line in gzip.decompress(archive.read_bytes()).decode().splitlines()]
    assert len(entries)==manifest['entries']
    records={e['path']:e.get('data',e.get('text')) for e in entries}
    ledger=sorted((v for k,v in records.items() if k.startswith('ledger/')),key=lambda x:x['sequence'])
    assert all(x['status']=='completed' for x in ledger),'Uncertain usage requires explicit reconciliation'
    groups={};models={};caps={}
    for record in ledger:
        index=f"{record['sequence']:05}.json";request=records['requests/'+index]['payload'];response=records['responses/'+index]
        assert hashlib.sha256(json.dumps(request,sort_keys=True).encode()).hexdigest()==record['request_sha256']
        assert response['usage']==record['usage']
        expected='gpt-5.4-2026-03-05' if record['endpoint']=='responses' else 'text-embedding-3-small'
        assert request['model']==expected and response['model']==expected
        models[expected]=models.get(expected,0)+1
        if record['endpoint']=='responses':
            expected_cap=8192 if 'readable_faithfulness' in record['run_id'] else 768
            assert request['max_output_tokens']==expected_cap
            caps[str(expected_cap)]=caps.get(str(expected_cap),0)+1
        groups.setdefault(record['run_id'],[]).append((record,request,response))
    summary=read(ROOT/'reports/ragas_strong_comparison.json');audited=[]
    mini=read(ROOT/'reports/ragas_mini_comparison.json');mini_rows={r['case_id']:r for r in mini['rows']}
    readable={r['case_id']:r for r in read(ROOT/'reports/ragas_representation_diagnostic.json')['rows']}
    for row in summary['rows']:
        for name in NAMES:
            old=readable[row['case_id']]['readable'] if name=='readable_faithfulness' else mini_rows[row['case_id']][name]['value']
            assert row[name]['mini']==old
            expected=row[name]['strong']
            if expected is None:continue
            calls=groups['ragas:'+name+':'+row['case_id']]
            outputs=[content(response) for record,p,response in calls if record['endpoint']=='responses']
            if name=='readable_faithfulness':
                statements=outputs[-1]['statements'];value=sum(bool(s['verdict']) for s in statements)/len(statements)
            elif 'context_precision' in name:
                verdicts=[int(o['verdict']) for o in outputs];value=sum(v*sum(verdicts[:i+1])/(i+1) for i,v in enumerate(verdicts))/(sum(verdicts)+1e-10)
            else:
                vectors=[response['data'] for record,p,response in calls if record['endpoint']=='embeddings']
                query=vectors[0][0]['embedding'];questions=[r['embedding'] for r in sorted(vectors[1],key=lambda x:x['index'])]
                value=statistics.mean(cosine(query,v) for v in questions)*int(not all(o['noncommittal'] for o in outputs))
            assert abs(value-expected)<1e-8,(name,row['case_id'])
            audited.append({'case_id':row['case_id'],'metric':name,'value':value})
    for name,stats in summary['metrics'].items():
        pairs=[r[name] for r in summary['rows'] if r[name]['mini'] is not None and r[name]['strong'] is not None]
        assert len(pairs)==stats['paired_cases']
        if pairs:
            assert abs(statistics.mean(r['strong'] for r in pairs)-stats['strong_mean'])<1e-10
            assert abs(statistics.mean(r['delta'] for r in pairs)-stats['mean_delta'])<1e-10
    known=sum(r['estimated_cost_usd'] for r in ledger)
    total=known+protocol['previous_equal_limit_cost_usd']
    assert abs(total-summary['cumulative_known_cost_usd'])<1e-10 and total<=3.+1e-10
    original=read(ROOT/'reports/outreach_readiness_summary.json')
    assert original['current']['strict_success']==7 and original['current']['outreach_ready']==4
    result={'frozen_input_hashes_verified':True,'original_mini_and_workflow_results_preserved':True,
        'provider_records_verified':len(ledger),'model_counts':models,'output_cap_counts':caps,
        'metric_values_recomputed':len(audited),'initial_equal_limit_failed_attempts':8,
        'initial_equal_limit_cost_usd':protocol['previous_equal_limit_cost_usd'],
        'followup_known_cost_usd':known,'cumulative_known_cost_usd':total,'cumulative_ceiling_usd':3.,
        'uncertain_attempts':0,'api_calls_during_audit':0}
    write(ROOT/'reports/ragas_strong_verification.json',result);return summary,result

def document(summary,verification):
    lines=['# RAGAS with a stronger judge: results and resource limits','',
        'The application answers did not change. This tests how RAGAS grades the same saved answers with GPT-5.4 instead of GPT-5.4 Mini. Original Mini results and the 7/10 strict / 4/8 outreach-ready workflow benchmark remain unchanged.','',
        '## Initial equal-limit trial','',
        'The first protocol kept the same 4,096-token faithfulness allowance as Mini. Four consecutive NLI responses hit that cap, yielding no valid faithfulness scores. All eight physical calls, their partial outputs and their $0.4917425 estimated cost are preserved in data/ragas_judge_comparison and reports/ragas_judge_comparison.json. The process was stopped between completed provider requests, without interrupting or losing an active request. This arm demonstrates a completion/resource problem; it cannot establish better or worse faithfulness.',
        '', '## Separately frozen technical follow-up','',
        'The follow-up raises only Strong faithfulness generation to 8,192 output tokens. Its prompts, actual RAGAS 0.4.4 algorithms, readable text, canonical sources, user context and reasoning effort remain unchanged. Mini used 4,096. Therefore faithfulness is a practical model-plus-output-allowance comparison, not a pure model-only causal experiment.',
        '', 'Answer relevance and no-reference context precision keep the same 768-token limit and exact raw-JSON inputs used with Mini. The embedding encoder remains text-embedding-3-small. No application generation, retrieval, contact enrichment, training or document-vector rebuild occurred. No custom Strong grades were repurchased.',
        '', 'All ten consumed synthetic requests remain in the case table, with nine recommendation cases eligible for faithfulness/context precision and ten for relevance. All first outcomes and errors are retained; no provider/parser retries. A single cumulative $3 cap covers BOTH initial failures and the follow-up. Budget stops and missing coverage remain explicit.',
        '', '## Paired results','',
        '| Metric | Mini | Stronger | Difference | Paired / applicable | Errors or missing |','|---|---:|---:|---:|---:|---:|']
    for name,stats in summary['metrics'].items():
        def fmt(value):return 'NA' if value is None else f'{value:.3f}'
        lines.append(f"| {NAMES[name]} | {fmt(stats['mini_mean'])} | {fmt(stats['strong_mean'])} | {fmt(stats['mean_delta'])} | {stats['paired_cases']}/{stats['applicable_cases']} | {stats['errors']} |")
    lines+=['', 'Means use exactly the same successfully scored cases in both arms. A score is not a task-success percentage, and different metrics must not be averaged into a new accuracy number. See the explicit missing/error cases below.',
        '', '## Case details','', '| Case | Metric | Mini | Stronger | Error |','|---|---|---:|---:|---|']
    for row in summary['rows']:
        for name in NAMES:
            item=row[name];values=['NA' if item[k] is None else f'{item[k]:.3f}' for k in ('mini','strong')]
            lines.append('| '+' | '.join([row['case_id'],NAMES[name]]+values+[(item['error'] or '').replace('|','/')])+' |')
    lines+=['', '## Interpretation','',
        'Higher scores mean the evaluator assigned higher values to unchanged answers. They are not product improvements. Lower context precision may be useful stricter rejection of weak evidence, or it may be grader error. Without independent human labels, neither direction establishes that one evaluator is correct.',
        '', 'Faithfulness measures inferred support for extracted statements, not whether a partner is scientifically suitable. RAGAS uses the changed model for both statement extraction and NLI verdicts, so differences can reflect changed statement granularity as well as different truth judgements. Outreach questions and self-referential claims about what a draft says can still be penalised because research sources do not contain the draft itself. No-reference context precision measures answer-conditioned usefulness over a mixed candidate pool, not exhaustive recall or collaboration-fit accuracy. Answer relevance uses generated-question embedding similarity, not full task compliance.',
        '', 'Concrete judge limitations: in N05 the stronger statement extractor produced 121 statements. Its NLI rejected "The answer presents Ghent University as a potential research discussion contact" while explaining that the context supports Ghent as a contact but does not contain the actual answer. In N09 it rejected "The individual contribution of Hellenic Mediterranean University needs confirmation" because the context does not specify that contribution. Such meta-statement/uncertainty judgements should not be automatically counted as demonstrated product hallucinations. The retained raw outputs allow inspection; none of these grades was overwritten.',
        '', 'This is a small, synthetic, previously consumed convenience sample with single grader draws. Stochastic variability is not separated from model changes. Faithfulness additionally changes output allowance. Do not claim population accuracy, customer validation, or proof that a more expensive model is automatically reliable.',
        '', '## Cost and reproducibility','',
        f"Initial failed trial: ${verification['initial_equal_limit_cost_usd']:.6f}. Follow-up: ${verification['followup_known_cost_usd']:.6f}. **Cumulative new estimate: ${verification['cumulative_known_cost_usd']:.6f}**, below $3; prior Mini spending is separate and unchanged. No uncertain usage.",
        '',f"Offline verification checked {verification['provider_records_verified']} follow-up provider payload/usage records, exact returned models/output caps and {verification['metric_values_recomputed']} metric values against raw responses and embeddings, plus unchanged frozen inputs and original scores. No audit API requests.",
        '', 'Rebuild this audit and report without API calls: `python3 scripts/report_ragas_strong.py`. Frozen inputs, protocols and portable evidence are in data/ragas_strong_comparison. The earlier equal-limit failure has its own archive. RAGAS dependencies remain optional evaluation-only packages in ignored runtime/ragas_env; the application still uses its existing backend.',
        '', '[Official GPT-5.4 model/pricing](https://developers.openai.com/api/docs/models/gpt-5.4), [RAGAS metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/).','']
    (ROOT/'docs/ragas-strong-comparison.md').write_text('\n'.join(lines))

if __name__=='__main__':
    summary,result=audit();document(summary,result);print(json.dumps(result,indent=2))
