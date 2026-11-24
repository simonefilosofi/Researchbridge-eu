"""Paired RAGAS judge comparison on frozen Mini inputs; separate $3 ceiling."""
import argparse, asyncio, csv, gzip, importlib.metadata, json, math, statistics
from pathlib import Path
try:
    from . import evaluate_ragas_mini as base
except ImportError:
    import evaluate_ragas_mini as base

ROOT=base.ROOT
RUN=ROOT/'runtime/ragas_judge_comparison'
DATA=ROOT/'data/ragas_judge_comparison'
MODEL='gpt-5.4-2026-03-05'
CAP=3.0
ORDER=('readable_faithfulness','answer_relevancy','llm_context_precision_without_reference','faithfulness')
read=base.read;write=base.write;sha=base.sha

def ledger():
    base.transport.RATES[MODEL]={'input':2.5,'cached':.25,'output':15.}
    base.transport.PRICING={'checked_at':'2026-11-23',
        'sources':['https://developers.openai.com/api/docs/models/gpt-5.4'],
        'notice':'Standard USD token estimates, not invoice. Separate $3 stronger-RAGAS-judge ceiling; previous Mini cost unchanged.'}
    provider=base.api.request
    def retain(endpoint,payload,timeout=90):
        sequence=len(list((RUN/'ledger').glob('*.json')))
        write(RUN/'requests'/f'{sequence:05}.json',{'endpoint':endpoint,'payload':payload})
        result=provider(endpoint,payload,timeout=timeout)
        write(RUN/'responses'/f'{sequence:05}.json',result);return result
    return base.transport.PaidLedger(RUN/'ledger',CAP,retain)

def freeze():
    if (DATA/'protocol.json').exists():return checked()
    base.checked()
    paths=[Path(__file__),ROOT/'scripts/evaluate_ragas_mini.py',ROOT/'scripts/evaluation_transport.py',
        ROOT/'scripts/openai_client.py',ROOT/'data/ragas_mini/protocol.json',
        ROOT/'data/ragas_mini/samples.json',ROOT/'data/ragas_mini/representation_samples.json',
        ROOT/'data/ragas_mini/representation_protocol.json',ROOT/'reports/ragas_mini_comparison.json',
        ROOT/'reports/ragas_representation_diagnostic.json',ROOT/'reports/outreach_readiness_summary.json']
    for name in ('samples.json','representation_samples.json'):
        target=DATA/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((ROOT/'data/ragas_mini'/name).read_bytes());paths.append(target)
    protocol={'created_at':base.custom.e.now(),'model':MODEL,
        'comparison_model':'gpt-5.4-mini-2026-03-17','ragas_version':importlib.metadata.version('ragas'),
        'api_ceiling_usd':CAP,'metric_order':list(ORDER),
        'scope':'Paired supplementary evaluator comparison, same ten consumed saved answers; no product changes or new final claim.',
        'only_intended_change':'Judge snapshot. Same actual RAGAS 0.4.4 algorithms/prompts, Mini adapter, reasoning none, output limits, context order, samples, applicability and embedding encoder.',
        'representations':'Raw-JSON faithfulness compared with raw-JSON Mini; readable-text faithfulness compared only with the existing identical readable-text Mini diagnostic. No mixed-format model comparison.',
        'cost_priority':'Complete readable faithfulness first, then answer relevancy, context precision, raw faithfulness. Each in frozen N01..N10 order. If $3 reservations stop acquisition, retain missing coverage explicitly; never raise cap automatically.',
        'grading':'Continuous metrics, no tuned threshold or task-accuracy conversion. Existing same-answer custom Strong grades reused rather than bought again. All first outcomes/errors retained; no provider/parser retries.',
        'limits':'Small synthetic convenience sample, single grader draws, no human ground truth or statistical claim of superiority. Source labels and existing custom Strong grades are correlated with the stronger judge.',
        'hashes':{str(p.relative_to(ROOT)):sha(p) for p in paths}}
    write(DATA/'protocol.json',protocol);return protocol

def checked():
    protocol=read(DATA/'protocol.json')
    if importlib.metadata.version('ragas')!=protocol['ragas_version']:raise ValueError('RAGAS version changed')
    for path,digest in protocol['hashes'].items():
        if sha(ROOT/path)!=digest:raise ValueError('Frozen comparison input changed: '+path)
    return protocol

async def run():
    checked();base.api.load_environment()
    if not base.api.load_environment()['key_configured']:raise ValueError('Configure provider key locally')
    # Reuse the identical adapter implementation without modifying its frozen file
    # or its Mini ledger/data. The global only chooses the outgoing model ID.
    base.MODEL=MODEL
    paid=ledger();llm,metrics=base.metric_instances(paid)
    from ragas.dataset_schema import SingleTurnSample
    by_name={m.name:m for m in metrics}
    readable={r['case_id']:r for r in read(DATA/'representation_samples.json')}
    samples=read(DATA/'samples.json')
    stop=None
    for name in ORDER:
        metric=by_name['faithfulness' if name=='readable_faithfulness' else name]
        llm.stage=metric.name
        for sample in samples:
            cid=sample['case']['id'];path=RUN/'metrics'/name/(cid+'.json')
            if path.exists():continue
            applicable=sample['faithfulness_applicable'] if 'faithfulness' in name else sample['context_precision_applicable'] if 'context_precision' in name else True
            record={'case_id':cid,'metric':name,'applicable':applicable,'value':None,'error':None}
            if applicable:
                response=readable[cid]['response'] if name=='readable_faithfulness' else sample['response']
                contexts=sample['faithfulness_contexts'] if 'faithfulness' in name else sample['retrieved_contexts']
                paid.run_id='ragas:'+name+':'+cid
                try:
                    value=float(await metric.single_turn_ascore(SingleTurnSample(user_input=sample['user_input'],response=response,retrieved_contexts=contexts),timeout=180))
                    if math.isfinite(value):record['value']=value
                    else:record['error']='Non-finite RAGAS result'
                except Exception as error:
                    record['error']=type(error).__name__+': '+str(error)[:600]
                    if paid.halt_reason:stop=paid.halt_reason
            write(path,record);print(cid,name,record['value'],record['error'] or '',flush=True)
            if stop:break
        if stop:break
    write(RUN/'disposition.json',{'stop_reason':stop,'new_paid_requests_required':False,
        'policy':'Do not retry or raise the cap automatically. Preserve incomplete coverage if any.'})
    report()

def report():
    checked();mini=read(ROOT/'reports/ragas_mini_comparison.json')
    readable=read(ROOT/'reports/ragas_representation_diagnostic.json')
    mini_rows={r['case_id']:r for r in mini['rows']}
    readable_rows={r['case_id']:r for r in readable['rows']}
    rows=[]
    for sample in read(DATA/'samples.json'):
        cid=sample['case']['id'];row={'case_id':cid}
        for name in ORDER:
            old=readable_rows[cid]['readable'] if name=='readable_faithfulness' else mini_rows[cid][name]['value']
            applicable=sample['faithfulness_applicable'] if 'faithfulness' in name else sample['context_precision_applicable'] if 'context_precision' in name else True
            path=RUN/'metrics'/name/(cid+'.json')
            result=read(path) if path.exists() else {'value':None,'applicable':applicable,'error':'Not executed'}
            row[name]={'mini':old,'strong':result['value'],'applicable':applicable,'error':result['error'],
                'delta':None if old is None or result['value'] is None else result['value']-old}
        rows.append(row)
    aggregate={}
    for name in ORDER:
        paired=[r[name] for r in rows if r[name]['mini'] is not None and r[name]['strong'] is not None]
        aggregate[name]={'mini_mean_all_scored':statistics.mean(r[name]['mini'] for r in rows if r[name]['mini'] is not None),
            'strong_mean_scored':statistics.mean(r[name]['strong'] for r in rows if r[name]['strong'] is not None) if any(r[name]['strong'] is not None for r in rows) else None,
            'paired_cases':len(paired),'applicable_cases':sum(r[name]['applicable'] for r in rows),
            'paired_mini_mean':statistics.mean(r['mini'] for r in paired) if paired else None,
            'paired_strong_mean':statistics.mean(r['strong'] for r in paired) if paired else None,
            'mean_paired_delta':statistics.mean(r['delta'] for r in paired) if paired else None,
            'higher':sum(r['delta']>1e-8 for r in paired),'lower':sum(r['delta']< -1e-8 for r in paired),
            'equal':sum(abs(r['delta'])<=1e-8 for r in paired),
            'errors':sum(bool(r[name]['error']) and r[name]['applicable'] for r in rows)}
    old=read(ROOT/'reports/outreach_readiness_summary.json')
    result={'created_at':base.custom.e.now(),'protocol_sha256':sha(DATA/'protocol.json'),
        'models':{'mini':'gpt-5.4-mini-2026-03-17','strong':MODEL},'ragas_version':read(DATA/'protocol.json')['ragas_version'],
        'same_frozen_inputs':True,'metrics':aggregate,'rows':rows,'ledger':ledger().summary(),
        'existing_custom_rubric':{'mini_accepted':mini['custom_mini_acceptable'],'mini_strict':mini['custom_mini_strict'],
            'strong_accepted':old['current']['judge_acceptable'],'strong_strict':old['current']['strict_success'],
            'new_custom_grading_calls':0},
        'disposition':read(RUN/'disposition.json') if (RUN/'disposition.json').exists() else None,
        'interpretation':'Evaluator sensitivity only. Different continuous metrics are not pass rates; an increase is not evidence the product improved. Prior scores unchanged.'}
    write(ROOT/'reports/ragas_judge_comparison.json',result)
    with (ROOT/'reports/ragas_judge_cases.csv').open('w',newline='') as handle:
        fields=['case_id','metric','mini','strong','delta','applicable','error'];writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader()
        for row in rows:
            for name in ORDER:writer.writerow(dict(case_id=row['case_id'],metric=name,**row[name]))
    entries=[{'path':str(p.relative_to(RUN)),'data':read(p)} for p in sorted(RUN.rglob('*.json'))]
    for name in ('protocol.json','samples.json','representation_samples.json'):
        entries.append({'path':'frozen/'+name,'data':read(DATA/name)})
    entries.append({'path':'frozen/compare_ragas_judges.py','text':Path(__file__).read_text()})
    archive=DATA/'evidence.jsonl.gz';archive.write_bytes(gzip.compress(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode(),mtime=0))
    write(DATA/'evidence_manifest.json',{'entries':len(entries),'sha256':sha(archive),'contains_credentials':False})
    print(json.dumps({'metrics':aggregate,'ledger':result['ledger'],'disposition':result['disposition']},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['freeze','run','report','smoke']);action=parser.parse_args().action
    if action=='freeze':print(json.dumps(freeze(),indent=2))
    elif action=='run':asyncio.run(run())
    elif action=='smoke':base.MODEL=MODEL;asyncio.run(base.smoke())
    else:report()
