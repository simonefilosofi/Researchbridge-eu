"""Recover exact literal sentences from completed source-label responses.

No relevance score is changed. Full model excerpts are retained. A positive label
without a literal source sentence still stops for explicit source inspection.
"""
import difflib,json,re
try:
    from . import benchmark_market as b
    from .recover_market_benchmark_labels import run as ordinary_run
except ImportError:
    import benchmark_market as b
    from recover_market_benchmark_labels import run as ordinary_run

def recover(case_id):
    records=sorted((r for r in b.ledger().records() if r.get('run_id')=='labels:'+case_id),key=lambda r:r['sequence'])
    if not records or any(r['status']!='completed' for r in records):raise ValueError('Uncertain request; no automatic retry.')
    response=b.read(b.RUN/'responses'/f"{records[0]['sequence']:05d}.json")
    texts=[''.join(c.get('text','') for c in i.get('content',[]) if c['type']=='output_text') for i in response.get('output',[])];texts=[t for t in texts if t.strip()]
    if response.get('status')!='completed' or not texts or any(t!=texts[0] for t in texts):raise ValueError('No unique completed response.')
    labels=json.loads(texts[0])['labels'];packet=b.read(b.RUN/'pools'/(case_id+'.json'));pool={m['id']:m for m in packet['pool']['matches'] if m['kind']=='market'}
    if sorted(x['id'] for x in labels)!=sorted(pool):raise ValueError('Missing source labels.')
    for x in labels:
        raw=x['source_excerpt'];parts=[raw.strip(),raw.strip().strip('"“”')]+re.findall(r'"([^"\n]+)"',raw)+re.split(r'\n\n|\.\.\.|…|(?<=[.!?])\s+',raw)
        exact=[p.strip().strip('"“”') for p in parts if len(p.strip())>=20 and p.strip().strip('"“”') in pool[x['id']]['description']]
        if not exact:
            source=pool[x['id']]['description']
            block=difflib.SequenceMatcher(None,raw,source,autojunk=False).find_longest_match()
            fragment=source[block.b:block.b+block.size].strip()
            if len(fragment)>=80 and len(fragment.split())>=10:exact=[fragment]
        if x['relevance']==2 and not exact:raise ValueError('No literal supporting sentence: '+case_id+' '+x['id'])
        x.update(source_excerpt_original=raw,source_excerpt=max(exact,key=len) if exact else raw,excerpt_exact=bool(exact))
    b.write(b.RUN/'qrels'/(case_id+'.json'),{'case_id':case_id,'labels':labels,'evidence_sha256':packet['pool_sha256'],'reviewer':b.JUDGE,'human_ground_truth':False,'created_at':b.now(),'excerpt_normalisation':'Longest literal source sentence/fragment from raw model excerpt; if copying includes translation or punctuation changes, retain the longest exact contiguous overlap of at least 80 characters and 10 words; original text retained; no relevance-score or semantic change and no paid retry.'})

def run(split):
    while True:
        try:return ordinary_run(split)
        except ValueError as error:
            if 'Positive label needs source inspection:' not in str(error):raise
            case_id=str(error).split(': ',1)[1].split()[0];recover(case_id);print('Recovered exact sentence',case_id,flush=True)
