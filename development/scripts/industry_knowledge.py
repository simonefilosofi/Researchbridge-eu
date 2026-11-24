"""Role-scoped retrieval over attributed European industry evidence notes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
try:
    from .openai_client import embed, load_environment, normalise
except ImportError:
    from openai_client import embed, load_environment, normalise

try:
    from .execution_budget import charge_tool
except ImportError:
    from execution_budget import charge_tool

ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'data/industry_evidence.json'
CACHE=ROOT/'runtime/industry_embeddings.json'
TYPES=('industry_problem','existing_solution','adoption_constraint','organisation')
SECTORS=('heat_pumps','forest_inventory','other')


REQUIRED_EVIDENCE={'industry_problem','existing_solution','adoption_constraint'}


def evidence_progress(knowledge):
    """Expose incomplete reads; only suggest IDs already discovered in this run."""
    records=list(knowledge.read.values())
    missing=REQUIRED_EVIDENCE-{r['entity_type'] for r in records}
    sectors={r['sector'] for r in records}
    pending=[i for i in sorted(knowledge.known) if i not in knowledge.read
             and knowledge.records[i]['entity_type'] in missing
             and (not sectors or knowledge.records[i]['sector'] in sectors)]
    return {'missing_evidence_types':sorted(missing),'discovered_unread_ids':pending}


class IndustryKnowledge:
    def __init__(self,path=DATA,cache=CACHE,method='semantic'):
        if method not in ('semantic','bm25'):raise ValueError('Unknown industry retrieval method.')
        self.data=json.loads(Path(path).read_text());self.records={r['id']:r for r in self.data['records']}
        self.cache=Path(cache);self.method=method;self.known=set();self.read={}
        if len(self.records)!=len(self.data['records']):raise ValueError('Duplicate industry record IDs.')
        for r in self.records.values():
            if r['entity_type'] not in TYPES or r['sector'] not in SECTORS[:2]:raise ValueError('Out-of-scope evidence type/sector.')
            if hashlib.sha256(r['text'].encode()).hexdigest()!=r['content_sha256']:raise ValueError('Industry note hash changed.')
            if r['european_scope'] not in ('EU','DE','GB','FI'):raise ValueError('Industry pilot has no verified scope for that location.')

    @staticmethod
    def input_text(record):return record['title']+'\n'+record['text']

    def index(self):
        model=load_environment()['embedding_model']
        cache=json.loads(self.cache.read_text()) if self.cache.exists() else {'model':model,'vectors':{},'calls':[]}
        if cache['model']!=model:raise ValueError('Industry embedding model changed; use a separate cache.')
        missing=[r for r in self.records.values() if hashlib.sha256(self.input_text(r).encode()).hexdigest() not in cache['vectors']]
        if missing:
            vectors,usage,_=embed([self.input_text(r) for r in missing],model)
            for r,v in zip(missing,vectors):cache['vectors'][hashlib.sha256(self.input_text(r).encode()).hexdigest()]=v
            cache['calls'].append({'inputs':len(missing),'usage':usage})
            self.cache.parent.mkdir(parents=True,exist_ok=True);self.cache.write_text(json.dumps(cache)+'\n')
        return {'model':model,'new_embeddings':len(missing),'records':len(self.records),'calls':cache['calls']}

    def search_knowledge(self,query,sector,entity_types=TYPES,timeout=25):
        charge_tool('industry.search_knowledge')
        if sector not in SECTORS or not set(entity_types)<=set(TYPES):raise ValueError('Industry role cannot widen entity or sector scope.')
        if not query.strip() or len(query)>350:raise ValueError('Use a focused industry query of 1-350 characters.')
        candidates=[r for r in self.records.values() if r['sector']==sector and r['entity_type'] in entity_types]
        if not candidates:return {'sector':sector,'results':[],'coverage':self.data['scope'],'embedding_usage':{}}
        usage={}
        if self.method=='semantic':
            if not self.cache.exists():raise ValueError('Industry embeddings missing; run industry_knowledge.py index.')
            cache=json.loads(self.cache.read_text());model=load_environment()['embedding_model']
            if cache['model']!=model:raise ValueError('Query/document embedding models differ.')
            vectors,usage,_=embed([query],model,timeout=timeout);q=vectors[0];ranked=[]
            for r in candidates:
                key=hashlib.sha256(self.input_text(r).encode()).hexdigest()
                if key not in cache['vectors']:raise ValueError('Industry embedding cache incomplete.')
                v=normalise(cache['vectors'][key])
                if len(v)!=len(q):raise ValueError('Embedding dimensions differ.')
                ranked.append((r,sum(a*b for a,b in zip(q,v))))
            ranked.sort(key=lambda pair:(-pair[1],pair[0]['id']))
        else:
            tokens=list(dict.fromkeys(re.findall(r'\w+',query.casefold())))[:64]
            expression=' OR '.join('"'+t+'"' for t in tokens)
            conn=sqlite3.connect(':memory:')
            try:
                conn.execute('CREATE VIRTUAL TABLE docs USING fts5(id UNINDEXED,title,text)')
                conn.executemany('INSERT INTO docs VALUES(?,?,?)',[(r['id'],r['title'],r['text']) for r in candidates])
                mapping={r['id']:r for r in candidates}
                ranked=[(mapping[i],-score) for i,score in conn.execute('SELECT id,bm25(docs,0,3,1) FROM docs WHERE docs MATCH ? ORDER BY bm25(docs,0,3,1),id',(expression,))] if expression else []
            finally:conn.close()
        # Diverse evidence types: problem, solution and constraints must not collapse into one vendor page.
        hits=[];seen=set()
        for record,score in ranked:
            if record['entity_type'] in seen:continue
            hits.append(dict(record,score=score));seen.add(record['entity_type'])
            if len(hits)==4:break
        self.known.update(r['id'] for r in hits)
        return {'sector':sector,'method':self.method,'results':hits,'coverage':self.data['scope'],
                'embedding_usage':usage,'notice':'Curated paraphrases, not verbatim web pages. Vendor descriptions and company identity do not establish demand.'}

    def read_source(self,source_ids):
        charge_tool('industry.read_source')
        if not source_ids or len(source_ids)>4 or len(set(source_ids))!=len(source_ids):raise ValueError('Read 1-4 distinct discovered evidence IDs.')
        if any(i not in self.known for i in source_ids):raise ValueError('Industry read denied: ID was not returned by this run search.')
        for i in source_ids:self.read[i]=self.records[i]
        return [self.read[i] for i in source_ids]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('index','search'))
    parser.add_argument('query',nargs='?',default='');parser.add_argument('--sector',choices=SECTORS,default='other')
    parser.add_argument('--method',choices=('semantic','bm25'),default='semantic');args=parser.parse_args()
    knowledge=IndustryKnowledge(method=args.method)
    print(json.dumps(knowledge.index() if args.action=='index' else knowledge.search_knowledge(args.query,args.sector),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
