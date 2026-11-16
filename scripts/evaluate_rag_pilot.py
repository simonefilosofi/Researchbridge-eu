"""Compare pilot BM25 and semantic RAG on identical passages and prompts."""
import argparse
import datetime as dt
import json
from pathlib import Path
import time

try:
    from .rag_pilot import retrieve, generate, passages, load_environment
except ImportError:
    from rag_pilot import retrieve, generate, passages, load_environment

ROOT=Path(__file__).resolve().parent.parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',type=Path,default=ROOT/'runtime/rag_pilot.db')
    p.add_argument('--cache',type=Path,default=ROOT/'runtime/rag_embeddings.db')
    p.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/development_cases.json')
    p.add_argument('--output',type=Path,default=ROOT/'reports/rag_pilot_evaluation.json')
    p.add_argument('--offline',action='store_true',help='BM25 only; no API calls or invented model results')
    p.add_argument('--retrieval-only',action='store_true',help='Compare both retrievers without generation calls')
    a=p.parse_args()
    cases=json.loads(a.cases.read_text())
    _,fingerprint,as_of=passages(a.db)
    if cases['as_of']!=as_of:
        p.exit(1,'Case and corpus dates differ.\n')
    results=[]
    for case in cases['cases']:
        for method in (('bm25',) if a.offline else ('bm25','semantic')):
            started=time.monotonic()
            result={'case_id':case['id'],'method':method}
            try:
                retrieved=retrieve(case.get('query') or case['scenario'],method,a.db,a.cache)
                ids=[r['project_id'] for r in retrieved['passages']]
                result.update(project_ids=ids,
                    expected_candidate_ranks={i:ids.index(i)+1 if i in ids else None for i in case['expected_candidate_ids']},
                    known_distractors_retrieved=[i for i in case['known_distractor_ids'] if i in ids],
                    context=retrieved['passages'],query_embedding_usage=retrieved['query_embedding_usage'])
                if a.offline or a.retrieval_only:
                    result['generation_status']='not_run_offline' if a.offline else 'not_run_retrieval_only'
                else:
                    generated=generate(case['scenario'],retrieved['passages'])
                    result['generation']=generated
                    answer=generated['answer']
                    result['generation_status']='completed_and_references_checked'
                    result['clarification_check']=(answer['status']=='clarification' and not answer['recommendations']) if case['kind']=='clarification' else 'not_applicable'
                    result['known_distractors_recommended']=[r['project_id'] for r in answer['recommendations'] if r['project_id'] in case['known_distractor_ids']]
                    result['human_support_and_usefulness_review']='pending'
            except (OSError,ValueError,KeyError,RuntimeError) as error:
                result.update(generation_status='failed',error=str(error))
            result['seconds']=round(time.monotonic()-started,3)
            results.append(result)
    report={'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'mode':'offline_preflight' if a.offline else ('live_retrieval_only' if a.retrieval_only else 'live_api'),
            'corpus_fingerprint':fingerprint,'as_of':as_of,'models':{k:v for k,v in load_environment().items() if k!='key_configured'},
            'notice':'Provisional development cases, not held-out expert judgments. Same pilot, one passage per project, prompt and context limits for both methods. Retrieval hit and valid citation are not proof of semantic support.',
            'runs':results}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(a.output),'mode':report['mode'],'runs':[
        {k:v for k,v in r.items() if k not in ('context','generation')} for r in results]},indent=2))
    if any(r['generation_status']=='failed' for r in results):
        p.exit(1,'Some live runs failed; inspect the saved report.\n')


if __name__=='__main__':
    main()
