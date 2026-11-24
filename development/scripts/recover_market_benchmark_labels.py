"""Resume source labelling from completed responses without repeating paid calls.

Only quotation formatting may be normalised automatically. Source semantics and
relevance scores are preserved. Non-exact positive evidence stops for inspection.
"""
import argparse,json,re
try:
    from . import benchmark_market as b
except ImportError:
    import benchmark_market as b

def recover(case_id):
    records=sorted((r for r in b.ledger().records() if r.get('run_id')=='labels:'+case_id),key=lambda r:r['sequence'])
    if not records or any(r['status']!='completed' for r in records):raise RuntimeError('Uncertain label request; no automatic retry.')
    response=b.read(b.RUN/'responses'/f"{records[0]['sequence']:05d}.json")
    texts=[''.join(c.get('text','') for c in i.get('content',[]) if c['type']=='output_text') for i in response.get('output',[])]
    texts=[t for t in texts if t.strip()]
    if response.get('status')!='completed' or not texts or any(t!=texts[0] for t in texts):raise RuntimeError('No unique completed structured response.')
    labels=json.loads(texts[0])['labels'];packet=b.read(b.RUN/'pools'/(case_id+'.json'));pool={m['id']:m for m in packet['pool']['matches'] if m['kind']=='market'}
    if sorted(r['id'] for r in labels)!=sorted(pool):raise ValueError('Missing or duplicate source labels.')
    for label in labels:
        raw=label['source_excerpt'];candidates=[raw.strip(),raw.strip().strip('"“”').strip()]+re.findall(r'"([^"\n]+)"',raw)+[part.strip() for part in raw.split('\n\n') if len(part.strip())>=20]
        exact=[q for q in candidates if q and q in pool[label['id']]['description']]
        quote=max(exact,key=len) if exact else raw
        label.update(source_excerpt_original=raw,source_excerpt=quote,excerpt_exact=bool(exact))
        if label['relevance']==2 and not exact:raise ValueError('Positive label needs source inspection: '+case_id+' '+label['id'])
    result={'case_id':case_id,'labels':labels,'evidence_sha256':packet['pool_sha256'],'reviewer':b.JUDGE,'human_ground_truth':False,'created_at':b.now(),'excerpt_normalisation':'Retained longest exact quoted source substring. Original raw excerpt retained; no relevance scores changed. First completed paid response used.','paid_label_attempts':len(records),'redundant_attempts_excluded':max(0,len(records)-1)}
    b.write(b.RUN/'qrels'/(case_id+'.json'),result);return result

def run(split):
    b.checked()
    while True:
        for case in b.cases(split):
            if not (b.RUN/'qrels'/(case['id']+'.json')).exists() and any(r.get('run_id')=='labels:'+case['id'] for r in b.ledger().records()):
                recover(case['id']);print('Recovered original response',case['id'],flush=True)
        try:return b.label(split)
        except ValueError as error:
            if str(error)!='Positive label lacks an exact source excerpt':raise

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--split',choices=['development','final'],default='development');args=parser.parse_args();print(json.dumps(run(args.split),indent=2))
