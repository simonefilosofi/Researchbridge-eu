"""Train/evaluate a regularised query adapter; OpenAI model/document vectors stay frozen."""
import argparse
from collections import defaultdict
from contextlib import closing
import hashlib
import json
import math
import random
from pathlib import Path
import sqlite3
import time
try:
    from .openai_client import embed, load_environment, normalise
    from .rag_pilot import passages, document_text, content_key, retrieve, DEFAULT_DB, DEFAULT_CACHE
except ImportError:
    from openai_client import embed, load_environment, normalise
    from rag_pilot import passages, document_text, content_key, retrieve, DEFAULT_DB, DEFAULT_CACHE

ROOT=Path(__file__).resolve().parent.parent
DEFAULT_CASES=ROOT/'data/evaluation/embedding_adaptation_cases.json'
DEFAULT_QUERIES=ROOT/'runtime/embedding_adaptation_queries.json'
# Predeclared before test retrieval results. Identity is a separate baseline, not a fitted candidate.
GRID={'ridge':[0.1,1.0,10.0],'strength':[0.25,0.5,1.0]}


def dot(a,b):
    if len(a)!=len(b):raise ValueError('Vector dimensions differ.')
    return sum(x*y for x,y in zip(a,b))


def validate_splits(cases):
    groups={s:{c['project_id'] for c in cases if c['split']==s} for s in ('train','validation','test')}
    if any(not ids for ids in groups.values()):raise ValueError('Every split needs projects.')
    if any(groups[a]&groups[b] for a,b in [('train','validation'),('train','test'),('validation','test')]):
        raise ValueError('Projects overlap between train, validation and test.')
    if len({c['id'] for c in cases})!=len(cases):raise ValueError('Case IDs must be unique.')
    if any(c['split'] not in groups for c in cases):raise ValueError('Invalid split.')
    return {s:len(ids) for s,ids in groups.items()}


def build_query_cache(dataset,output):
    model=load_environment()['embedding_model'];output=Path(output)
    cache=json.loads(output.read_text()) if output.exists() else {'model':model,'vectors':{},'calls':[]}
    if cache['model']!=model:raise ValueError('Query cache uses a different model.')
    missing=list(dict.fromkeys(c['query'] for c in dataset['cases'] if content_key(c['query']) not in cache['vectors']))
    for start in range(0,len(missing),32):
        batch=missing[start:start+32];vectors,usage,resolved=embed(batch,model)
        if resolved!=model:raise ValueError('Unexpected embedding model.')
        cache['vectors'].update({content_key(t):v for t,v in zip(batch,vectors)})
        cache['calls'].append({'inputs':len(batch),'usage':usage})
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(cache)+'\n')
    return cache


def document_vectors(rows,cache_path,model):
    with closing(sqlite3.connect(Path(cache_path).resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        vectors=[]
        for row in rows:
            item=conn.execute('SELECT vector_json FROM embeddings WHERE model=? AND content_hash=?',
                (model,content_key(document_text(row)))).fetchone()
            if item is None:raise ValueError('Document embedding missing.')
            vectors.append(normalise(json.loads(item[0])))
    return vectors


def cholesky_solve(matrix,targets):
    """Solve an SPD system with many RHS columns; small experiment, standard library only."""
    n=len(matrix);d=len(targets[0]);lower=[[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            value=matrix[i][j]-sum(lower[i][k]*lower[j][k] for k in range(j))
            if i==j:
                if value<=0:raise ValueError('Ridge matrix is not positive definite.')
                lower[i][j]=math.sqrt(value)
            else:lower[i][j]=value/lower[j][j]
    y=[]
    for i in range(n):
        y.append([(targets[i][k]-sum(lower[i][j]*y[j][k] for j in range(i)))/lower[i][i] for k in range(d)])
    x=[[0.0]*d for _ in range(n)]
    for i in range(n-1,-1,-1):
        x[i]=[(y[i][k]-sum(lower[j][i]*x[j][k] for j in range(i+1,n)))/lower[i][i] for k in range(d)]
    return x


def fit_adapter(cases,queries,rows,vectors,ridge):
    if ridge<=0:raise ValueError('Ridge regularisation must be positive.')
    train=[c for c in cases if c['split']=='train']
    if not train:raise ValueError('Training split is empty.')
    by_project=defaultdict(list)
    for row,vector in zip(rows,vectors):by_project[row['project_id']].append(vector)
    # Training objective: map query to normalised centroid of the seed project's passages.
    centroids={pid:normalise([sum(v[k] for v in group)/len(group) for k in range(len(group[0]))])
               for pid,group in by_project.items()}
    anchors=[normalise(queries[content_key(c['query'])]) for c in train]
    residuals=[[target-q for target,q in zip(centroids[c['project_id']],vector)] for c,vector in zip(train,anchors)]
    gram=[[dot(a,b)+(ridge if i==j else 0) for j,b in enumerate(anchors)] for i,a in enumerate(anchors)]
    coefficients=cholesky_solve(gram,residuals)
    return {'ridge':ridge,'anchors':anchors,'coefficients':coefficients,'training_case_ids':[c['id'] for c in train]}


def transform(query,adapter,strength):
    if not strength:return normalise(query)
    weights=[dot(query,a) for a in adapter['anchors']]
    correction=[sum(w*c[k] for w,c in zip(weights,adapter['coefficients'])) for k in range(len(query))]
    return normalise([q+strength*delta for q,delta in zip(query,correction)])


def rank_projects(query,rows,vectors):
    scores={}
    for row,vector in zip(rows,vectors):
        pid=row['project_id'];score=dot(query,vector)
        scores[pid]=max(scores.get(pid,-2.0),score)
    return [pid for pid,_ in sorted(scores.items(),key=lambda pair:(-pair[1],pair[0]))]


def measure(cases,queries,rows,vectors,adapter=None,strength=0):
    results=[]
    for case in cases:
        q=normalise(queries[content_key(case['query'])])
        if adapter is not None:q=transform(q,adapter,strength)
        ranking=rank_projects(q,rows,vectors);rank=ranking.index(case['project_id'])+1
        results.append({'case_id':case['id'],'project_id':case['project_id'],'kind':case['kind'],
                        'rank':rank,'top5':ranking[:5]})
    return metrics(results)


def metrics(results):
    n=len(results)
    return {'queries':n,'hit_at_1':sum(r['rank']==1 for r in results)/n,
            'known_positive_recall_at_5':sum(r['rank']<=5 for r in results)/n,
            'mrr_at_10':sum(1/r['rank'] if r['rank']<=10 else 0 for r in results)/n,
            'per_query':results}


def paired_uncertainty(baseline,adapted,resamples=5000):
    by_project=defaultdict(list)
    for b,a in zip(baseline,adapted):
        if b['case_id']!=a['case_id']:raise ValueError('Paired case IDs differ.')
        before=1/b['rank'] if b['rank']<=10 else 0
        after=1/a['rank'] if a['rank']<=10 else 0
        by_project[a['project_id']].append(after-before)
    projects=sorted(by_project);rng=random.Random(20261117);samples=[]
    for _ in range(resamples):
        values=[v for pid in rng.choices(projects,k=len(projects)) for v in by_project[pid]]
        samples.append(sum(values)/len(values))
    samples.sort();values=[v for group in by_project.values() for v in group]
    return {'method':'Paired project-cluster bootstrap, keeping both queries together; 5,000 resamples; percentile interval. Exploratory synthetic source-recovery test.',
            'delta_test_mrr_at_10':sum(values)/len(values),
            'percentile_95_interval':[samples[int(.025*resamples)],samples[min(int(.975*resamples),resamples-1)]]}


def experiment(dataset,query_cache,db_path=DEFAULT_DB,doc_cache=DEFAULT_CACHE):
    split_counts=validate_splits(dataset['cases']);rows,fingerprint,_=passages(db_path)
    if fingerprint!=dataset['corpus_fingerprint']:raise ValueError('Corpus fingerprint changed.')
    model=query_cache['model'];queries=query_cache['vectors'];vectors=document_vectors(rows,doc_cache,model)
    if any(content_key(c['query']) not in queries for c in dataset['cases']):raise ValueError('Query cache incomplete.')
    validation=[c for c in dataset['cases'] if c['split']=='validation']
    val_baseline=measure(validation,queries,rows,vectors)
    candidates=[];fitted={};started=time.monotonic()
    for ridge in GRID['ridge']:
        adapter=fit_adapter(dataset['cases'],queries,rows,vectors,ridge);fitted[ridge]=adapter
        for strength in GRID['strength']:
            result=measure(validation,queries,rows,vectors,adapter,strength)
            candidates.append({'ridge':ridge,'strength':strength,**{k:v for k,v in result.items() if k!='per_query'}})
    # Validation MRR@10 is primary. Ties prefer smaller strength and stronger regularisation.
    selected=max(candidates,key=lambda c:(c['mrr_at_10'],c['known_positive_recall_at_5'],c['hit_at_1'],-c['strength'],c['ridge']))
    adapter=fitted[selected['ridge']];adapter['strength']=selected['strength']
    adapter.update(model=model,corpus_fingerprint=fingerprint,
        dataset_sha256=hashlib.sha256(json.dumps(dataset,sort_keys=True).encode()).hexdigest())
    # Selection is complete before computing any test rank.
    selected_sha=hashlib.sha256(json.dumps(adapter,sort_keys=True).encode()).hexdigest()
    test=[c for c in dataset['cases'] if c['split']=='test']
    baseline=measure(test,queries,rows,vectors);adapted=measure(test,queries,rows,vectors,adapter,adapter['strength'])
    bm25=[]
    for case in test:
        ranking=[r['project_id'] for r in retrieve(case['query'],'bm25',db_path,limit=5)['passages']]
        rank=ranking.index(case['project_id'])+1 if case['project_id'] in ranking else len({r['project_id'] for r in rows})+1
        bm25.append({'case_id':case['id'],'project_id':case['project_id'],'kind':case['kind'],'rank':rank,'top5':ranking})
    # BM25 is truncated at five; MRR@10 is deliberately not claimed.
    lexical=metrics(bm25);lexical.pop('mrr_at_10');lexical['rank_notice']='Ranks outside top five are a miss sentinel, not an exact full rank.'
    wins=sum(a['rank']<b['rank'] for a,b in zip(adapted['per_query'],baseline['per_query']))
    losses=sum(a['rank']>b['rank'] for a,b in zip(adapted['per_query'],baseline['per_query']))
    promote=(selected['mrr_at_10']>val_baseline['mrr_at_10'] and adapted['mrr_at_10']>baseline['mrr_at_10']
             and adapted['known_positive_recall_at_5']>=baseline['known_positive_recall_at_5'])
    report={'corpus_fingerprint':fingerprint,'embedding_model':model,'project_split_counts':split_counts,
        'grid':GRID,'selection_rule':'Highest validation MRR@10, then recall@5, hit@1; ties prefer smaller strength, larger ridge. Test is evaluated after selection, once; no retuning on test.',
        'validation_baseline':val_baseline,'validation_candidates':candidates,'selected_parameters':selected,
        'selected_adapter_sha256_before_test':selected_sha,'test':{'bm25':lexical,'frozen_embeddings':baseline,'trained_adapter':adapted},
        'paired_rank_changes':{'improved':wins,'worsened':losses,'unchanged':len(test)-wins-losses},
        'promotion_gate_pass':promote,'application_adapter_enabled':False,
        'uncertainty':paired_uncertainty(baseline['per_query'],adapted['per_query']),
        'model_scope':'A learned linear residual query adapter; OpenAI encoder weights and passage vectors remain frozen.',
        'training_and_evaluation_seconds':round(time.monotonic()-started,3),
        'notice':dataset['label_notice']+' Only the seed project is labelled positive: other retrieved projects may also be valid. This measures source recovery, not actual collaboration quality. Promotion gate is an exploratory criterion, not statistical evidence.'}
    return adapter,report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('embed','train'))
    p.add_argument('--cases',type=Path,default=DEFAULT_CASES)
    p.add_argument('--queries',type=Path,default=DEFAULT_QUERIES)
    p.add_argument('--model-output',type=Path,default=ROOT/'runtime/query_adapter.json')
    p.add_argument('--report',type=Path,default=ROOT/'reports/embedding_adaptation_evaluation.json')
    args=p.parse_args();dataset=json.loads(args.cases.read_text());validate_splits(dataset['cases'])
    if args.action=='embed':
        cache=build_query_cache(dataset,args.queries);print(json.dumps({'query_vectors':len(cache['vectors']),'model':cache['model']}))
    else:
        adapter,report=experiment(dataset,json.loads(args.queries.read_text()))
        for path,value in [(args.model_output,adapter),(args.report,report)]:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({k:v for k,v in report.items() if k not in ('validation_baseline','validation_candidates','test')},indent=2))


if __name__=='__main__':main()
