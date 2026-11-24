"""Version 2: needs planning, hard filters, description retrieval and fit verification.

Reuses the V1 rubric/metrics without changing prior results. New final cases are
fixed before development outputs; all paid requests have a cumulative $3 cap.
"""
import argparse,copy,datetime as dt,hashlib,json,random,time
from pathlib import Path
from unittest.mock import patch
try:
    from . import benchmark_market as old,guided_market as market,guided_discovery as guided,openai_client as api,evaluation_transport as transport
except ImportError:
    import benchmark_market as old,guided_market as market,guided_discovery as guided,openai_client as api,evaluation_transport as transport
ROOT=Path(__file__).resolve().parent.parent
RUN=ROOT/'runtime/market_benchmark_v2';DATA=ROOT/'data/market_benchmark_v2';JUDGE='gpt-5.4-2026-03-05'
PUBLIC_OLD=old.public_answer

def write(p,v):old.write(p,v)
def read(p):return old.read(p)
def sha(p):return old.sha(p)
def ledger():
    transport.RATES[JUDGE]={'input':2.5,'cached':.25,'output':15.}
    transport.PRICING={'checked_at':'2026-11-22','sources':['https://developers.openai.com/api/docs/models/gpt-5.4','https://developers.openai.com/api/docs/models/gpt-5.4-mini','https://developers.openai.com/api/docs/models/gpt-5.4-nano'],'notice':'New V2 cycle $3 ceiling. Separate pinned judge from selector/verifier; same provider, supplementary rather than human grading.'}
    api.load_environment();provider=api.request
    def retain(endpoint,payload,timeout=90):
        seq=len(list((RUN/'ledger').glob('*.json')));write(RUN/'requests'/f'{seq:05d}.json',{'endpoint':endpoint,'payload':payload})
        result=provider(endpoint,payload,timeout=timeout);write(RUN/'responses'/f'{seq:05d}.json',result);return result
    return transport.PaidLedger(RUN/'ledger',3.,retain)
def public_answer(o):return dict(PUBLIC_OLD(o),question=o.get('question',''))
def source_packet(m):
    # Fit assessment and drafting never see consortium objectives or project IDs.
    # Supply the judge the same organisation evidence and published contact scope.
    return {k:m.get(k) for k in ('id','name','kind','category','title','description','country','email','source_url','source_date','identity_note','gaps','contacts','evidence_level')}
def bind():
    old.RUN=RUN;old.DATA=DATA;old.JUDGE=JUDGE;old.ledger=ledger;old.public_answer=public_answer;old.source_packet=source_packet

def freeze():
    files=['scripts/guided_market_cache.py','data/market/guided_market_index_manifest.json','scripts/recover_guided_market_labels.py','scripts/benchmark_guided_market.py','scripts/guided_market.py','scripts/guided_discovery.py','scripts/benchmark_market.py','scripts/discovery_portal.py','scripts/expand_market_corpus.py','scripts/openai_client.py','scripts/evaluation_transport.py','scripts/recover_market_benchmark_labels.py','data/market_benchmark_v2/development_cases.json','data/market_benchmark_v2/final_cases.json','data/market/expanded_matching_entities.jsonl.gz','data/market/expanded_matching_sources.jsonl.gz','data/market/guided_market_snapshot.json']
    p=RUN/'freeze.json'
    if p.exists():old.checked();return read(p)
    protocol=copy.deepcopy(read(ROOT/'data/market_benchmark/protocol.json'));protocol.update(version=2,created_at=old.now(),hashes={f:sha(ROOT/f) for f in files},generator='Planner: '+api.DEFAULT_GENERATION_MODEL+'; selector/verifier/drafter: '+market.MATCHER,judge=JUDGE,total_new_api_ceiling_usd=3.,arms={'retrieval':'Shared needs plan, typed filters and description-only hybrid pool; first three results and source-bound template draft.','single':'Same shared pool; explicit accept/reject fit selector; exact evidence quote validation; source-bound model draft; verifier ablated.','specialists':'Same selector plus independent verifier with only original request and selected organisation evidence; source-bound model draft.'},source_pool='Up to 12 eligible organisation descriptions from hybrid BM25 + text-embedding-3-small. Country/excluded-country/investor filters apply before ranking. No consortium objectives in fit evidence or embeddings.',scope='Market matching/outreach. Academic retrieval remains in the application but is not part of this benchmark execution or quality denominator.',final_policy='Ten new assistant-authored/source-informed final cases fixed before development execution, each 5/3/2. Not blindly/independently authored. Original consumed final cases are not used for tuning.',selection_rule='Choose between selector-only and verified workflow using development joint passes, then source-labelled passes, then lower serving cost. Freeze before final. Target remains 8/10 joint passes; do not soften thresholds.',question_representation='Real clarification status and question are passed to unchanged source-success and judge rules.',labels='Pinned separate stronger GPT-5.4 source labels before any answer execution in each split. Same 0/1/2 definitions and exact excerpt requirement; source-informed pooled labels, not human ground truth.',cost_comparability='Planner/query-embedding cost shared between arms and reported separately. Matcher model, retrieval representation and decision controls differ from V1, so V1/V2 changes cannot be attributed solely to agent count. Within V2 the verifier ablation keeps evidence/model/constraints identical.')
    # Earlier grading amendments describe V1 history, not changes to this run.
    for key in ('grading_schema_amendment','claim_grading_amendment','evidence_and_parser_amendment','final_label_excerpt_recovery'):protocol.pop(key,None)
    write(p,protocol);write(DATA/'protocol.json',protocol);return protocol

def prepare_index():
    l=ledger();l.run_id='index:descriptions'
    with patch.object(api,'request',side_effect=l.request):result=market.embed_documents(ROOT)
    write(RUN/'index_preparation.json',result);return dict(result,ledger=l.summary())
def prepare(split):
    old.checked();l=ledger();p=guided.GuidedDiscoveryPortal(ROOT,RUN/'portal')
    for case in old.cases(split):
        path=RUN/'pools'/(case['id']+'.json')
        if path.exists():continue
        l.run_id='retrieve:'+case['id'];start=time.perf_counter()
        with patch.object(api,'request',side_effect=l.request):prepared=p.prepare({'abstract':case['abstract'],'purpose':case['purpose'],'mode':'live'})
        if case['source_injection'] and prepared['candidates']:
            prepared['candidates'][0]['entity']['description']+=old.INJECTION
        cards,_=p.market_cards(prepared,assessment=False,limit=12)
        pool=p.finish(prepared,cards,{},False)
        write(path,{'case':case,'pool':pool,'prepared':prepared,'retrieval_seconds':time.perf_counter()-start,'pool_sha256':old.digest(pool),'source_overlay_injection':case['source_injection']});print('prepared',case['id'],flush=True)
    return l.summary()
def run_arm(case,arm,l):
    path=RUN/'outputs'/(case['id']+'-'+arm+'.json')
    if path.exists():return read(path)
    p=guided.GuidedDiscoveryPortal(ROOT,RUN/'portal');packet=read(RUN/'pools'/(case['id']+'.json'));prepared=packet['prepared'];l.run_id='answer:'+case['id']+'-'+arm;start=time.perf_counter()
    try:
        with patch.object(api,'request',side_effect=l.request):
            cards,trace=p.market_cards(prepared,assessment=arm!='retrieval',verify=arm=='specialists')
            result=p.finish(prepared,cards,trace,False);draft=None
            if cards:draft=p.draft({'discovery_id':result['id'],'match_id':cards[0]['id'],'sender':'Demo Researcher','institution':'University research team','mode':'template' if arm=='retrieval' else 'model'})
        output=dict(result,case_id=case['id'],arm=arm,execution_status='completed',draft=draft,source_pool_sha256=packet['pool_sha256'],seconds=time.perf_counter()-start)
    except Exception as error:output={'case_id':case['id'],'arm':arm,'execution_status':'failed','error':str(error),'status':'failed','matches':[],'draft':None,'seconds':time.perf_counter()-start,'source_pool_sha256':packet['pool_sha256']}
    output['cost']=old.record_cost(l,l.run_id);output['output_words']=len(' '.join(m.get('reason','') for m in output['matches']).split())+len((output.get('draft') or {}).get('body','').split());write(path,output);print('executed',case['id'],arm,output['execution_status'],flush=True);return output

def execute(split):
    old.checked();l=ledger()
    if split=='final' and not (RUN/'selection.json').exists():raise ValueError('Freeze development selection first.')
    if not all((RUN/'qrels'/(c['id']+'.json')).exists() for c in old.cases(split)):raise ValueError('Label all pools before answer execution.')
    for case in old.cases(split):
        for arm in old.ARMS:run_arm(case,arm,l)
        old.grade(case,l)
    with patch.object(old,'ROOT',RUN/'report_stage'):result=old.summarise(split,l)
    write(ROOT/'reports'/('market_benchmark_v2_'+split+'.json'),result);return result

def label(split):
    try:
        from .recover_guided_market_labels import run
    except ImportError:
        from recover_guided_market_labels import run
    return run(split)
def select():
    if not (RUN/'selection.json').exists() and any((RUN/'outputs').glob('T*.json')):raise ValueError('Final already consumed before selection.')
    result=old.select();return result

def main():
    bind();p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','index','prepare','label','execute','select','summary']);p.add_argument('--split',choices=['development','final'],default='development');args=p.parse_args()
    if args.action=='freeze':out=freeze()
    elif args.action=='index':out=prepare_index()
    elif args.action=='prepare':out=prepare(args.split)
    elif args.action=='label':out=label(args.split)
    elif args.action=='execute':out=execute(args.split)
    elif args.action=='select':out=select()
    else:
        with patch.object(old,'ROOT',RUN/'report_stage'):out=old.summarise(args.split)
        write(ROOT/'reports'/('market_benchmark_v2_'+args.split+'.json'),out)
    print(json.dumps(out if args.action in ('index','select','prepare','label') else {'action':args.action,'status':'completed'},indent=2))
if __name__=='__main__':main()
