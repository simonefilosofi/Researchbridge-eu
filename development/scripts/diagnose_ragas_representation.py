"""Prespecified rendering diagnostic; retain original RAGAS scores, share the $1 cap."""
import argparse, asyncio, hashlib, json, math
from pathlib import Path
try:
    from . import evaluate_ragas_mini as study
except ImportError:
    import evaluate_ragas_mini as study

def render(output):
    parts=[];run=output.get('run') or {}
    if run.get('question'):parts.append(run['question'])
    for match in run.get('matches',[]):
        parts.append('\n'.join(str(match.get(k) or '') for k in
            ('name','title','location','reason','evidence_quote','next_step','email','source_url')))
        parts.extend(match.get('gaps',[]))
    for item in output['drafts']:
        draft=item['result']
        if draft.get('status')=='drafted':
            parts.append('\n'.join(str(draft.get(k) or '') for k in ('recipient','subject','body')))
        else:parts.extend(str(draft.get(k) or '') for k in ('notice','source_url'))
    return '\n\n'.join(p for p in parts if p)

def freeze():
    path=study.DATA/'representation_protocol.json'
    if path.exists():return study.read(path)
    samples=[]
    for sample in study.read(study.DATA/'samples.json'):
        cid=sample['case']['id'];output=study.read(study.RUN/'outputs'/(cid+'.json'))
        samples.append({'case_id':cid,'response':render(output),
            'applicable':sample['faithfulness_applicable'],'user_input':sample['user_input'],
            'contexts':sample['faithfulness_contexts'],'original_output_sha256':sample['output_sha256']})
    study.write(study.DATA/'representation_samples.json',samples)
    protocol={'created_at':study.custom.e.now(),
        'reason':'Observed raw-JSON statement extraction includes execution/status metadata and answer-reports statements. This is an adapter diagnostic, not a prompt-quality repair.',
        'selection':'All ten original requests retained; nine recommendation cases applicable. No case selection by score.',
        'rendering':'Concatenate unchanged names, titles, locations, reasons, literal quotes, next steps, gaps, email/source links and draft recipient/subject/body. Exclude technical JSON keys, run IDs, traces, internal provider metadata and service-policy boilerplate. No new paraphrases or factual corrections.',
        'metric':'Actual unchanged RAGAS Faithfulness; same Mini, context, user research self-report and output cap.',
        'policy':'Additional representation-sensitivity diagnostic; never overwrite raw-JSON metrics. Uses the SAME durable ledger and cumulative $1 cap. A budget stop leaves explicit missing coverage.',
        'hashes':{'script':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'samples':study.sha(study.DATA/'representation_samples.json')}}
    study.write(path,protocol);return protocol

async def run():
    protocol=study.read(study.DATA/'representation_protocol.json');study.checked()
    assert protocol['hashes']['script']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    assert protocol['hashes']['samples']==study.sha(study.DATA/'representation_samples.json')
    from ragas.dataset_schema import SingleTurnSample
    from ragas.metrics import Faithfulness
    paid=study.ledger();llm,_=study.adapters(paid);metric=Faithfulness(llm=llm)
    study.no_parser_retries(metric.statement_generator_prompt);study.no_parser_retries(metric.nli_statements_prompt)
    for sample in study.read(study.DATA/'representation_samples.json'):
        cid=sample['case_id'];path=study.RUN/'readable_faithfulness'/(cid+'.json')
        if path.exists():continue
        record={'case_id':cid,'applicable':sample['applicable'],'value':None,'error':None}
        if sample['applicable']:
            paid.run_id='ragas:readable_faithfulness:'+cid
            try:
                value=float(await metric.single_turn_ascore(SingleTurnSample(user_input=sample['user_input'],response=sample['response'],retrieved_contexts=sample['contexts']),timeout=180))
                if math.isfinite(value):record['value']=value
                else:record['error']='Non-finite result'
            except Exception as error:
                record['error']=str(error)[:500];study.write(path,record)
                if paid.halt_reason:raise
        study.write(path,record);print(cid,record,flush=True)
    study.report()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','run']);args=p.parse_args()
    if args.action=='freeze':print(json.dumps(freeze(),indent=2))
    else:asyncio.run(run())
