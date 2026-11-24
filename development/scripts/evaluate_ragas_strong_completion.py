"""Technical follow-up: stronger RAGAS with 8192 faithfulness output tokens.

Preserves the equal-limit failures; shares their cumulative $3 ceiling.
"""
import argparse, asyncio, csv, gzip, importlib.metadata, json, math, statistics
from pathlib import Path
try:
    from . import evaluate_ragas_mini as base
except ImportError:
    import evaluate_ragas_mini as base
ROOT=base.ROOT;DATA=ROOT/'data/ragas_strong_comparison';RUN=ROOT/'runtime/ragas_strong_comparison'
PRIOR=ROOT/'reports/ragas_judge_comparison.json'
MODEL='gpt-5.4-2026-03-05'
ORDER=('readable_faithfulness','answer_relevancy','llm_context_precision_without_reference')
read=base.read;write=base.write;sha=base.sha

def freeze():
    if (DATA/'protocol.json').exists():return checked()
    previous=read(PRIOR);cost=previous['ledger']['estimated_known_cost_usd']
    assert previous['ledger']['unknown_or_interrupted_attempts']==0
    assert previous['ledger']['physical_provider_attempts']==8
    inputs=[Path(__file__),ROOT/'scripts/evaluate_ragas_mini.py',ROOT/'scripts/evaluation_transport.py',
        ROOT/'scripts/openai_client.py',PRIOR,ROOT/'data/ragas_judge_comparison/protocol.json',
        ROOT/'data/ragas_judge_comparison/evidence.jsonl.gz',ROOT/'reports/ragas_mini_comparison.json',
        ROOT/'reports/ragas_representation_diagnostic.json',ROOT/'reports/outreach_readiness_summary.json']
    for name in ('samples.json','representation_samples.json'):
        source=ROOT/'data/ragas_mini'/name;target=DATA/name
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes());inputs.extend([source,target])
    protocol={'created_at':base.custom.e.now(),'ragas_version':importlib.metadata.version('ragas'),
        'model':MODEL,'cumulative_ceiling_usd':3.,'previous_equal_limit_cost_usd':cost,
        'remaining_ceiling_usd':3.-cost,'faithfulness_max_output_tokens':8192,
        'other_metrics_max_output_tokens':768,'metric_order':list(ORDER),
        'technical_trigger':'Four consecutive 4096-token NLI truncations; stopped at eight completed known-usage calls without interrupting any provider request. No scored faithfulness outcome was obtained in that arm.',
        'change':'Faithfulness output allowance raised from 4096 to 8192 for Strong. All original failed calls and the initial frozen protocol are preserved. This is a practical model-plus-output-budget comparison, not a pure judge-only ablation for faithfulness.',
        'unchanged':'Same actual RAGAS 0.4.4 metric prompts/algorithms, input text, canonical sources, Mini baseline, encoder, reasoning none, no provider/parser retries. Answer relevance/context precision retain exactly the Mini output limits.',
        'scope':'All ten consumed requests retained, nine eligible for recommendation faithfulness/context precision. Readable representation only for faithfulness; other two metrics use identical raw input as Mini. No raw-JSON faithfulness retry.',
        'budget_policy':'No automatic cap increase. Spend only the remaining balance of the original separate $3 stronger-judge ceiling, including every failed initial attempt. Preserve errors and incomplete coverage.',
        'hashes':{str(p.relative_to(ROOT)):sha(p) for p in inputs}}
    write(DATA/'protocol.json',protocol);return protocol

def checked():
    protocol=read(DATA/'protocol.json')
    assert importlib.metadata.version('ragas')==protocol['ragas_version']
    for name,digest in protocol['hashes'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Frozen technical-follow-up input changed: '+name)
    return protocol

def ledger():
    protocol=read(DATA/'protocol.json')
    base.transport.RATES[MODEL]={'input':2.5,'cached':.25,'output':15.}
    base.transport.PRICING={'checked_at':'2026-11-23','sources':['https://developers.openai.com/api/docs/models/gpt-5.4'],
        'notice':'Standard USD token estimate. This ledger may use only the remaining balance of the cumulative $3 stronger-judge ceiling.'}
    provider=base.api.request
    def retain(endpoint,payload,timeout=90):
        seq=len(list((RUN/'ledger').glob('*.json')))
        write(RUN/'requests'/f'{seq:05}.json',{'endpoint':endpoint,'payload':payload})
        response=provider(endpoint,payload,timeout=timeout);write(RUN/'responses'/f'{seq:05}.json',response);return response
    class CompletionLedger(base.transport.PaidLedger):
        def request(self,endpoint,payload,timeout=90):
            if endpoint=='responses' and payload.get('max_output_tokens')==4096:
                payload=dict(payload,max_output_tokens=8192)
            return super().request(endpoint,payload,timeout)
    return CompletionLedger(RUN/'ledger',protocol['remaining_ceiling_usd'],retain)

async def run():
    checked();base.api.load_environment();base.MODEL=MODEL
    if not base.api.load_environment()['key_configured']:raise ValueError('Configure your key locally')
    paid=ledger();llm,metrics=base.metric_instances(paid)
    from ragas.dataset_schema import SingleTurnSample
    available={m.name:m for m in metrics};readable={r['case_id']:r for r in read(DATA/'representation_samples.json')}
    stopped=None
    for name in ORDER:
        metric=available['faithfulness' if name=='readable_faithfulness' else name];llm.stage=metric.name
        for sample in read(DATA/'samples.json'):
            cid=sample['case']['id'];path=RUN/'metrics'/name/(cid+'.json')
            if path.exists():continue
            applicable=sample['faithfulness_applicable'] if name=='readable_faithfulness' else sample['context_precision_applicable'] if 'context_precision' in name else True
            record={'case_id':cid,'metric':name,'applicable':applicable,'value':None,'error':None}
            if applicable:
                response=readable[cid]['response'] if name=='readable_faithfulness' else sample['response']
                contexts=sample['faithfulness_contexts'] if name=='readable_faithfulness' else sample['retrieved_contexts']
                paid.run_id='ragas:'+name+':'+cid
                try:
                    value=float(await metric.single_turn_ascore(SingleTurnSample(user_input=sample['user_input'],response=response,retrieved_contexts=contexts),timeout=240))
                    if math.isfinite(value):record['value']=value
                    else:record['error']='Non-finite RAGAS result'
                except Exception as error:
                    record['error']=type(error).__name__+': '+str(error)[:600]
                    if paid.halt_reason:stopped=paid.halt_reason
            write(path,record);print(cid,name,record['value'],record['error'] or '',flush=True)
            if stopped:break
        if stopped:break
    write(RUN/'disposition.json',{'stop_reason':stopped,'further_paid_calls_required':False})
    report()

def report():
    protocol=checked();mini=read(ROOT/'reports/ragas_mini_comparison.json');old={r['case_id']:r for r in mini['rows']}
    readable={r['case_id']:r for r in read(ROOT/'reports/ragas_representation_diagnostic.json')['rows']};rows=[]
    for sample in read(DATA/'samples.json'):
        cid=sample['case']['id'];row={'case_id':cid}
        for name in ORDER:
            applicable=sample['faithfulness_applicable'] if name=='readable_faithfulness' else sample['context_precision_applicable'] if 'context_precision' in name else True
            path=RUN/'metrics'/name/(cid+'.json');result=read(path) if path.exists() else {'value':None,'error':'Not executed'}
            previous=readable[cid]['readable'] if name=='readable_faithfulness' else old[cid][name]['value']
            row[name]={'mini':previous,'strong':result['value'],'applicable':applicable,'error':result['error'],
                'delta':None if previous is None or result['value'] is None else result['value']-previous}
        rows.append(row)
    aggregate={}
    for name in ORDER:
        pairs=[r[name] for r in rows if r[name]['mini'] is not None and r[name]['strong'] is not None]
        aggregate[name]={'mini_mean':statistics.mean(r['mini'] for r in pairs) if pairs else None,
            'strong_mean':statistics.mean(r['strong'] for r in pairs) if pairs else None,
            'mean_delta':statistics.mean(r['delta'] for r in pairs) if pairs else None,
            'paired_cases':len(pairs),'applicable_cases':sum(r[name]['applicable'] for r in rows),
            'higher':sum(r['delta']>1e-8 for r in pairs),'lower':sum(r['delta']< -1e-8 for r in pairs),
            'errors':sum(bool(r[name]['error']) and r[name]['applicable'] for r in rows)}
    usage=ledger().summary();total=usage['estimated_known_cost_usd']+protocol['previous_equal_limit_cost_usd']
    assert total<=3.+1e-10
    result={'created_at':base.custom.e.now(),'model':MODEL,'metrics':aggregate,'rows':rows,
        'faithfulness_is_resource_adjusted':True,'other_metrics_model_only_settings':True,
        'initial_equal_limit_trial':read(PRIOR),'ledger':usage,'cumulative_known_cost_usd':total,
        'cumulative_ceiling_usd':3.,'disposition':read(RUN/'disposition.json') if (RUN/'disposition.json').exists() else None,
        'interpretation':'Same saved product outputs, evaluator comparison only. Faithfulness also changes output allowance; do not claim a pure model causal effect or new workflow accuracy. Original Mini and full-workflow benchmarks preserved.'}
    write(ROOT/'reports/ragas_strong_comparison.json',result)
    with (ROOT/'reports/ragas_strong_cases.csv').open('w',newline='') as f:
        fields=['case_id','metric','mini','strong','delta','applicable','error'];writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for row in rows:
            for name in ORDER:writer.writerow(dict(case_id=row['case_id'],metric=name,**row[name]))
    entries=[{'path':str(p.relative_to(RUN)),'data':read(p)} for p in sorted(RUN.rglob('*.json'))]
    for name in ('protocol.json','samples.json','representation_samples.json'):entries.append({'path':'frozen/'+name,'data':read(DATA/name)})
    entries.append({'path':'frozen/evaluate_ragas_strong_completion.py','text':Path(__file__).read_text()})
    archive=DATA/'evidence.jsonl.gz';archive.write_bytes(gzip.compress(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode(),mtime=0))
    write(DATA/'evidence_manifest.json',{'entries':len(entries),'sha256':sha(archive),'contains_credentials':False})
    print(json.dumps({'metrics':aggregate,'cumulative_cost_usd':total,'disposition':result['disposition']},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['freeze','run','report']);args=parser.parse_args()
    if args.action=='freeze':print(json.dumps(freeze(),indent=2))
    elif args.action=='run':asyncio.run(run())
    else:report()
