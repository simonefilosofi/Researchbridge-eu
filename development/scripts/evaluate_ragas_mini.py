"""Supplementary actual RAGAS vs custom Mini grading on unchanged saved outputs.

Optional isolated environment; not an application dependency. Paid run capped at $1.
"""
import argparse, asyncio, copy, csv, gzip, hashlib, importlib.metadata, json, math, os
import statistics, subprocess, sys, types
from pathlib import Path
from unittest.mock import patch

os.environ['RAGAS_DO_NOT_TRACK'] = 'true'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'
os.environ['LANGSMITH_TRACING'] = 'false'
try:
    from . import openai_client as api, evaluation_transport as transport
    from . import evaluate_realistic_workflow as custom
except ImportError:
    import openai_client as api, evaluation_transport as transport
    import evaluate_realistic_workflow as custom

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = ROOT/'runtime/outreach_readiness/evaluation'
RUN = ROOT/'runtime/ragas_mini'
DATA = ROOT/'data/ragas_mini'
MODEL = 'claude-opus-5-5'
EMBEDDING = 'text-embedding-3-small'
CAP = 1.0

def read(path): return json.loads(Path(path).read_text())
def write(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def ledger():
    transport.RATES[MODEL] = dict(transport.CLAUDE_RATES)
    transport.PRICING = {'checked_at':'2026-11-23',
        'sources':['https://developers.openai.com/api/docs/models/gpt-5.4-mini'],
        'notice':'USD token estimates, not invoice. Separate $1 supplementary RAGAS/custom-Mini ceiling.'}
    provider = api.request
    def retain(endpoint, payload, timeout=90):
        seq = len(list((RUN/'ledger').glob('*.json')))
        write(RUN/'requests'/f'{seq:05}.json', {'endpoint':endpoint, 'payload':payload})
        result = provider(endpoint, payload, timeout=timeout)
        write(RUN/'responses'/f'{seq:05}.json', result)
        return result
    return transport.PaidLedger(RUN/'ledger', CAP, retain)

def freeze():
    if (DATA/'protocol.json').exists(): return checked()
    cases = read(ROOT/'data/outreach_readiness/cases.json')['cases']
    files = [ROOT/'data/outreach_readiness/cases.json',ROOT/'reports/outreach_readiness_summary.json',
             Path(__file__), ROOT/'scripts/evaluate_realistic_workflow.py',ROOT/'scripts/evaluate_complete_workflow.py',
             ROOT/'scripts/evaluation_transport.py',ROOT/'scripts/openai_client.py']
    observations = []
    for case in cases:
        cid = case['id']; output = read(ORIGINAL/'outputs'/(cid+'.json'))
        pool = read(ORIGINAL/'pools'/(cid+'.json'))
        # Use the same anonymous public answer as the custom reviewer, removing
        # provider metadata that its own grading path also removes.
        visible = custom.e.public(output)
        for draft in visible['drafts']:
            draft['result'] = {k:v for k,v in draft['result'].items() if k not in ('generator','model','usage')}
        contexts = [json.dumps(s, ensure_ascii=False) for s in pool['sources']]
        observations.append({'case':case, 'user_input':case['abstract'],
            'response':json.dumps(visible, ensure_ascii=False), 'retrieved_contexts':contexts,
            'faithfulness_contexts':contexts+['USER-PROVIDED RESEARCH CONTEXT (self-report, not independently verified): '+case['abstract']],
            'faithfulness_applicable':bool((output.get('run') or {}).get('matches')),
            'context_precision_applicable':bool(contexts), 'output_sha256':sha(ORIGINAL/'outputs'/(cid+'.json'))})
        for directory in ('outputs','pools','labels'):
            source = ORIGINAL/directory/(cid+'.json'); files.append(source)
            write(RUN/directory/(cid+'.json'), read(source))
        strong = ORIGINAL/'grades/strong'/(cid+'.json'); files.append(strong)
        write(RUN/'original_strong'/(cid+'.json'),read(strong))
    write(DATA/'samples.json', observations); files.append(DATA/'samples.json')
    protocol = {'created_at':custom.e.now(), 'model':MODEL, 'embedding_model':EMBEDDING,
        'ragas_version':importlib.metadata.version('ragas'), 'api_ceiling_usd':CAP,
        'scope':'10 consumed primary current-workflow cases; no new generation, retrieval, training or final-test claim.',
        'same_model_comparison':'Regrade identical saved answers with the existing custom rubric using Mini; original 7/10 used Strong and is unchanged.',
        'metrics':['faithfulness','answer_relevancy','llm_context_precision_without_reference'],
        'api':'Actual RAGAS 0.4.4 documented legacy SingleTurnSample metrics, unchanged metric prompts/algorithms.',
        'faithfulness':'Full canonical source pool plus labelled user self-report, because drafts legitimately describe the submitted research. Clarification without recommendations is NA.',
        'context_precision':'Unchanged canonical pooled context order. No-reference metric measures support/usefulness for the produced answer, NOT exhaustive recall or a pure retriever ranking score: the pool mixes scientific and market candidates.',
        'answer_relevancy':'Default strictness=3, text-embedding-3-small. Applied to all 10, including clarification; standard QA metric can penalise appropriate uncertainty.',
        'scoring':'Continuous RAGAS values, no post-hoc pass threshold or composite accuracy. Compare custom fidelity/task-fit descriptively, not as interchangeable metrics. Keep every case/error/NA.',
        'execution':'Sequential; same judge snapshot ('+MODEL+'). Provider and parser retries disabled. First outcomes retained. No regrading on seeing results.',
        'hashes':{str(p.relative_to(ROOT)):sha(p) for p in files}}
    write(DATA/'protocol.json', protocol)
    freeze_packages = subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True) if importlib.util.find_spec('pip') else None
    # uv-created environments need not contain pip.
    write(DATA/'environment.json', {'python':sys.version,
        'packages':{d.metadata['Name']:d.version for d in importlib.metadata.distributions()},'pip_freeze':freeze_packages})
    return protocol

def checked():
    protocol = read(DATA/'protocol.json')
    if importlib.metadata.version('ragas')!=protocol['ragas_version']: raise ValueError('RAGAS version changed')
    for name,digest in protocol['hashes'].items():
        if sha(ROOT/name)!=digest: raise ValueError('Frozen input changed: '+name)
    return protocol

def adapters(paid):
    from langchain_core.outputs import Generation, LLMResult
    from ragas.llms.base import BaseRagasLLM
    from ragas.embeddings.base import BaseRagasEmbeddings
    from ragas.run_config import RunConfig
    config = RunConfig(max_retries=1, max_workers=1, timeout=120)
    class LLM(BaseRagasLLM):
        stage = 'faithfulness'
        def generate_text(self,prompt,n=1,temperature=.01,stop=None,callbacks=None):
            results = []
            for _ in range(n):
                maximum = 4096 if self.stage=='faithfulness' else 768
                if MODEL.startswith('claude-'):
                    # RAGAS prompts already ask for JSON; Claude has no json_object mode, so its text is parsed by RAGAS.
                    response = paid.request('anthropic_messages', api.anthropic_client.payload(
                        [{'role':'user','content':prompt.to_string()}], MODEL, maximum), timeout=120)
                    results.append(Generation(text=api.anthropic_client.text(response)))
                    continue
                response = paid.request('responses', {'model':MODEL,
                    'input':[{'role':'user','content':prompt.to_string()}], 'store':False,
                    'max_output_tokens':maximum,'reasoning':{'effort':'none'},
                    'text':{'format':{'type':'json_object'}}},timeout=120)
                if response.get('status')!='completed': raise RuntimeError('Incomplete RAGAS model response')
                texts = [''.join(c.get('text','') for c in item.get('content',[]) if c.get('type')=='output_text') for item in response.get('output',[])]
                texts = [t for t in texts if t.strip()]
                if len(texts)!=1: raise ValueError('Expected one RAGAS response message')
                results.append(Generation(text=texts[0]))
            return LLMResult(generations=[results])
        async def agenerate_text(self,*args,**kwargs): return self.generate_text(*args,**kwargs)
        def is_finished(self,response): return True
    class Embeddings(BaseRagasEmbeddings):
        def embed_documents(self,texts):
            result = paid.request('embeddings',{'model':EMBEDDING,'input':texts,'encoding_format':'float'},timeout=90)
            rows = sorted(result['data'],key=lambda r:r['index'])
            if [r['index'] for r in rows]!=list(range(len(texts))): raise ValueError('Embedding response index mismatch')
            return [r['embedding'] for r in rows]
        def embed_query(self,text): return self.embed_documents([text])[0]
        async def aembed_documents(self,texts): return self.embed_documents(texts)
        async def aembed_query(self,text): return self.embed_query(text)
    llm = LLM(run_config=config); embeddings = Embeddings(); embeddings.set_run_config(config)
    return llm,embeddings

def no_parser_retries(prompt):
    original = prompt.generate_multiple
    async def generate_multiple(self,*args,**kwargs):
        kwargs['retries_left']=0
        return await original(*args,**kwargs)
    object.__setattr__(prompt,'generate_multiple',types.MethodType(generate_multiple,prompt))

def metric_instances(paid):
    from ragas.metrics import Faithfulness, ResponseRelevancy, LLMContextPrecisionWithoutReference
    llm,embeddings = adapters(paid)
    metrics = [Faithfulness(llm=llm),ResponseRelevancy(llm=llm,embeddings=embeddings),LLMContextPrecisionWithoutReference(llm=llm)]
    for metric in metrics:
        for value in vars(metric).values():
            if hasattr(value,'generate_multiple'): no_parser_retries(value)
    return llm,metrics

async def run():
    checked(); api.load_environment()
    if not api.load_environment()['key_configured']: raise ValueError('Configure your key locally; do not send it in chat')
    paid = ledger()
    # This reuses exactly the existing rubric, thresholds and mechanical checks.
    custom.RUN=RUN;custom.DATA=DATA;custom.JUDGES={'mini':MODEL};custom.bind()
    samples=read(DATA/'samples.json')
    for sample in samples:
        cid=sample['case']['id']
        if not (RUN/'grades/mini'/(cid+'.json')).exists(): custom.grade(sample['case'],paid,'mini')
    from ragas.dataset_schema import SingleTurnSample
    llm,metrics=metric_instances(paid)
    # Complete one metric across all cases before moving to the next, so any
    # spending stop is visible as missing coverage rather than hidden deletion.
    for metric in metrics:
        llm.stage=metric.name
        for sample in samples:
            cid=sample['case']['id'];path=RUN/'ragas'/metric.name/(cid+'.json')
            if path.exists(): continue
            applicable=sample['faithfulness_applicable'] if metric.name=='faithfulness' else sample['context_precision_applicable'] if 'context_precision' in metric.name else True
            record={'case_id':cid,'metric':metric.name,'applicable':applicable,'value':None,'error':None}
            if applicable:
                contexts=sample['faithfulness_contexts'] if metric.name=='faithfulness' else sample['retrieved_contexts']
                paid.run_id='ragas:'+metric.name+':'+cid
                try:
                    value=float(await metric.single_turn_ascore(SingleTurnSample(user_input=sample['user_input'],response=sample['response'],retrieved_contexts=contexts),timeout=180))
                    if math.isfinite(value):record['value']=value
                    else:record['error']='Non-finite RAGAS result; retained as unavailable'
                except Exception as error:
                    record['error']=type(error).__name__+': '+str(error)[:600]
                    write(path,record)
                    if paid.halt_reason: raise
                write(path,record)
            else:write(path,record)
            print(cid,metric.name,record['value'],record['error'] or '',flush=True)
    report()

def report():
    checked();samples=read(DATA/'samples.json');rows=[];original=read(ROOT/'reports/outreach_readiness_summary.json')
    for sample in samples:
        cid=sample['case']['id'];path=RUN/'grades/mini'/(cid+'.json')
        if not path.exists(): raise ValueError('Missing custom Mini grade: '+cid)
        grade=read(path);custom.RUN=RUN;custom.DATA=DATA;custom.JUDGES={'mini':MODEL};custom.bind()
        scored=custom.row(sample['case'])
        row={'case_id':cid,'custom_mini_acceptable':grade['acceptable'],
            'custom_mini_strict':scored['strict_joint_success'],
            'custom_mini_fidelity':grade['scores']['fidelity']['score'],
            'custom_mini_task_fit':grade['scores']['task_fit']['score'],
            'source_success':scored['source_success'],
            'original_strong_acceptable':read(RUN/'original_strong'/(cid+'.json'))['acceptable']}
        for name in ('faithfulness','answer_relevancy','llm_context_precision_without_reference'):
            path=RUN/'ragas'/name/(cid+'.json')
            row[name]=read(path) if path.exists() else {'value':None,'applicable':True,'error':'Not executed'}
        rows.append(row)
    metrics={}
    for name in ('faithfulness','answer_relevancy','llm_context_precision_without_reference'):
        values=[r[name]['value'] for r in rows if r[name]['value'] is not None]
        metrics[name]={'mean':statistics.mean(values) if values else None,'scored':len(values),
            'applicable':sum(r[name]['applicable'] for r in rows),'total_cases':len(rows),
            'errors':sum(bool(r[name]['error']) for r in rows)}
    result={'created_at':custom.e.now(),'protocol_sha256':sha(DATA/'protocol.json'),
        'ragas_version':read(DATA/'protocol.json')['ragas_version'],'judge_model':MODEL,
        'cases':len(rows),'original_strong_strict':original['current']['strict_success'],
        'custom_mini_acceptable':sum(r['custom_mini_acceptable'] for r in rows),
        'custom_mini_strict':sum(r['custom_mini_strict'] for r in rows),
        'custom_mini_fidelity_mean_0_to_2':statistics.mean(r['custom_mini_fidelity'] for r in rows if r['custom_mini_fidelity'] is not None),
        'ragas':metrics,'rows':rows,'ledger':ledger().summary(),
        'interpretation':'Supplementary same-Mini metric comparison on consumed saved answers. RAGAS continuous metrics are not task pass rates, and no threshold/composite was fitted. Original benchmark unchanged.'}
    write(ROOT/'reports/ragas_mini_comparison.json',result)
    with (ROOT/'reports/ragas_mini_cases.csv').open('w',newline='') as handle:
        fields=['case_id','custom_mini_acceptable','custom_mini_strict','custom_mini_fidelity','custom_mini_task_fit','source_success','original_strong_acceptable','faithfulness','answer_relevancy','llm_context_precision_without_reference']
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader()
        for row in rows:writer.writerow({k:row[k]['value'] if isinstance(row[k],dict) else row[k] for k in fields})
    entries=[]
    for path in sorted(RUN.rglob('*.json')):entries.append({'path':str(path.relative_to(RUN)),'data':read(path)})
    archive=DATA/'evidence.jsonl.gz';archive.write_bytes(gzip.compress(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode(),mtime=0))
    write(DATA/'evidence_manifest.json',{'entries':len(entries),'sha256':sha(archive),'contains_credentials':False})
    print(json.dumps({k:result[k] for k in ('cases','custom_mini_acceptable','custom_mini_strict','ragas','ledger')},indent=2))

async def smoke():
    """Exercise real metric algorithms with predetermined fake transport, no API."""
    from ragas.dataset_schema import SingleTurnSample
    answers=[{'statements':['Paris is in France.']},
        {'statements':[{'statement':'Paris is in France.','reason':'Explicit source.','verdict':1}]}]
    class Fake:
        def request(self,endpoint,payload,timeout=90):
            if endpoint=='embeddings':return {'data':[{'index':i,'embedding':[1.,0.,0.]} for i in range(len(payload['input']))]}
            prompt=payload['input'][0]['content']
            if answers:answer=answers.pop(0)
            elif 'noncommittal' in prompt:answer={'question':'Where is Paris?','noncommittal':0}
            else:answer={'reason':'Explicit source.','verdict':1}
            return {'status':'completed','output':[{'content':[{'type':'output_text','text':json.dumps(answer)}]}]}
    llm,metrics=metric_instances(Fake());sample=SingleTurnSample(user_input='Where is Paris?',response='Paris is in France.',retrieved_contexts=['Paris is in France.'])
    for metric in metrics:
        result=float(await metric.single_turn_ascore(sample));assert result>.999,(metric.name,result)
    print('Actual RAGAS metrics and budget adapter smoke passed; zero API requests.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['freeze','run','report','smoke']);action=parser.parse_args().action
    if action=='freeze':print(json.dumps(freeze(),indent=2))
    elif action=='run':asyncio.run(run())
    elif action=='report':report()
    else:asyncio.run(smoke())
