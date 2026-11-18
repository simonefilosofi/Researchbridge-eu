"""Fair full-abstract/window retrieval comparison over the same project universe."""
import argparse
from contextlib import closing
import datetime as dt
import hashlib
import json
from pathlib import Path
import random
import re
import sqlite3
import time
try:
    from . import rag_pilot, embedding_adapter, prepare_embedding_adaptation
    from .research_workflow import source_sentences
except ImportError:
    import rag_pilot, embedding_adapter, prepare_embedding_adaptation
    from research_workflow import source_sentences
ROOT=Path(__file__).resolve().parent.parent


def sha(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def build_full_abstract(catalogue,window_db,target):
    target=Path(target)
    if target.resolve() in {Path(catalogue).resolve(),Path(window_db).resolve()}:
        raise ValueError('Use a separate full-abstract database.')
    rows,parent,as_of=rag_pilot.passages(window_db)
    participants={r['project_id']:r['participants'] for r in rows};ids=set(participants)
    with closing(sqlite3.connect(Path(catalogue).resolve().as_uri()+'?mode=ro',uri=True)) as source:
        source.row_factory=sqlite3.Row
        projects=[dict(r) for r in source.execute('SELECT * FROM projects ORDER BY project_id') if r['project_id'] in ids]
    if len(projects)!=len(ids) or any(not p['objective'].strip() for p in projects):raise ValueError('Missing parent objectives.')
    fingerprint=sha({'representation':'full_abstract','parent':parent,'projects':[(p['project_id'],hashlib.sha256(p['objective'].encode()).hexdigest()) for p in projects]})
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        existing,found,_=rag_pilot.passages(target)
        if found==fingerprint:return {'projects':len(projects),'passages':len(existing),'corpus_fingerprint':fingerprint,'reused':True}
        raise ValueError('Different full-abstract database exists; use a new path.')
    with closing(sqlite3.connect(target)) as db:
        db.executescript("""CREATE TABLE passages(id TEXT UNIQUE,project_id TEXT,title TEXT,acronym TEXT,text TEXT,
            source_url TEXT,source_updated_at TEXT,start_date TEXT,end_date TEXT,participants_json TEXT,
            char_start INTEGER,char_end INTEGER,content_hash TEXT);
            CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
            CREATE VIRTUAL TABLE passage_search USING fts5(title,acronym,text,content='passages',content_rowid='rowid',tokenize='unicode61 remove_diacritics 2');""")
        with db:
            for p in projects:
                text=p['objective'];digest=hashlib.sha256(text.encode()).hexdigest();pid=p['project_id']
                db.execute('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (f'project:{pid}:objective:full:{digest[:12]}',pid,p['title'],p['acronym'],text,p['source_url'],p['updated_at'],p['start_date'],p['end_date'],json.dumps(participants[pid],ensure_ascii=False),0,len(text),digest))
            db.execute("INSERT INTO passage_search(passage_search) VALUES('rebuild')")
            db.executemany('INSERT INTO metadata VALUES(?,?)',[('corpus_fingerprint',fingerprint),('as_of',as_of),('parent_window_fingerprint',parent)])
    return {'projects':len(projects),'passages':len(projects),'corpus_fingerprint':fingerprint,'reused':False}


def freeze_specification(window_db,baseline_db,prior_cases,engage_manifest):
    rows,fingerprint,as_of=rag_pilot.passages(window_db)
    prior,_,_=rag_pilot.passages(baseline_db)
    excluded={r['project_id'] for r in prior}
    excluded.update(c['project_id'] for c in json.loads(Path(prior_cases).read_text())['cases'])
    by_project={}
    for row in rows:by_project.setdefault(row['project_id'],[]).append(row)
    eligible=set(by_project)-excluded
    engage=json.loads(Path(engage_manifest).read_text())
    alliance={p for u in engage['institution_coverage'] for p in u['selected_project_ids']}&eligible
    rng=random.Random(20261118)
    cohort=rng.sample(sorted(alliance),min(12,len(alliance)))
    cohort+=rng.sample(sorted(eligible-set(cohort)),48-len(cohort));rng.shuffle(cohort)
    projects=[]
    with closing(sqlite3.connect((ROOT/'runtime/researchbridge.db').resolve().as_uri()+'?mode=ro',uri=True)) as db:
        objectives=dict(db.execute('SELECT project_id,objective FROM projects'))
    for index,pid in enumerate(cohort):
        group=by_project[pid]
        parent=dict(group[0],id='project:'+pid+':objective',text=objectives[pid])
        sentences=source_sentences([parent])
        projects.append({'project_id':pid,'split':'train' if index<24 else 'validation' if index<32 else 'test',
            'title':group[0]['title'],'acronym':group[0]['acronym'],'sentences':sentences})
    specification={'version':1,'seed':20261118,'as_of':as_of,'corpus_fingerprint':fingerprint,
        'project_split_counts':{'train':24,'validation':8,'test':16},'excluded_prior_project_ids':sorted(excluded),
        'query_evidence_policy':'Full original objective, independent of either retrieval layout; sentences retain source URLs and project identity.',
        'seed_policy':'12 eligible ENGAGE projects plus 36 other fresh projects, shuffled before project-disjoint splits; no retrieval scores or old final questions used.',
        'label_notice':'Synthetic source-recovery labels with one known-positive seed. Other candidates can be relevant. Not independent collaboration judgments.',
        'generation_model':prepare_embedding_adaptation.load_environment()['generation_model'],
        'generation_prompt_sha256':hashlib.sha256(prepare_embedding_adaptation.PROMPT.encode()).hexdigest(),
        'selection_rule':'Validation known-positive Recall@5, then MRR@10, then fewer stored vectors. Freeze before test; no selection from test ranks.',
        'projects':projects}
    return specification


def lexical_ranking(query,db_path):
    tokens=list(dict.fromkeys(re.findall(r'\w+',query.casefold())))[:64]
    if not tokens:return []
    match=' OR '.join('"'+t+'"' for t in tokens)
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        rows=db.execute("""SELECT p.project_id FROM passage_search JOIN passages p ON p.rowid=passage_search.rowid
            WHERE passage_search MATCH ? ORDER BY bm25(passage_search,3.0,5.0,1.0),p.id""",(match,)).fetchall()
    return list(dict.fromkeys(r[0] for r in rows))


def evaluate(cases,query_cache,layouts):
    vectors=query_cache['vectors'];model=query_cache['model'];reports={};universe=None
    for name,paths in layouts.items():
        rows,fingerprint,_=rag_pilot.passages(paths['db']);ids={r['project_id'] for r in rows}
        if universe is not None and ids!=universe:raise ValueError('Representations search different project universes.')
        universe=ids
        doc_vectors=embedding_adapter.document_vectors(rows,paths['cache'],model)
        results=[];times=[]
        for case in cases:
            if case['project_id'] not in ids:raise ValueError('Labelled seed absent from candidate corpus.')
            started=time.perf_counter()
            ranking=embedding_adapter.rank_projects(vectors[rag_pilot.content_key(case['query'])],rows,doc_vectors)
            times.append(time.perf_counter()-started)
            results.append({'case_id':case['id'],'project_id':case['project_id'],'kind':case['kind'],'rank':ranking.index(case['project_id'])+1,'top5':ranking[:5]})
        reports[name]={'vector_count':len(rows),'corpus_fingerprint':fingerprint,'metrics':embedding_adapter.metrics(results),
            'by_kind':{kind:embedding_adapter.metrics([r for r in results if r['kind']==kind]) for kind in ('similarity','capability')},
            'ranking_seconds_excluding_loading_query_embedding_and_transport':{'total':sum(times),'mean':sum(times)/len(times)}}
    lexical=[]
    for case in cases:
        ranking=lexical_ranking(case['query'],layouts['full_abstract']['db'])
        rank=ranking.index(case['project_id'])+1 if case['project_id'] in ranking else len(universe)+1
        lexical.append({'case_id':case['id'],'project_id':case['project_id'],'kind':case['kind'],'rank':rank,'top5':ranking[:5]})
    reports['bm25_full_abstract']={'metrics':embedding_adapter.metrics(lexical),'notice':'Lexical baseline on full abstracts; not a chunking-only comparison against window BM25.'}
    return reports


def choose(reports):
    names=('full_abstract','sliding_window')
    return max(names,key=lambda name:(reports[name]['metrics']['known_positive_recall_at_5'],reports[name]['metrics']['mrr_at_10'],-reports[name]['vector_count']))


def prepare_query_adapter(dataset,query_cache,layout,path):
    """Freeze adapter parameters using training/validation only; no test ranks."""
    rows,fingerprint,_=rag_pilot.passages(layout['db'])
    vectors=embedding_adapter.document_vectors(rows,layout['cache'],query_cache['model'])
    validation=[c for c in dataset['cases'] if c['split']=='validation']
    candidates=[];fitted={}
    for ridge in embedding_adapter.GRID['ridge']:
        adapter=embedding_adapter.fit_adapter(dataset['cases'],query_cache['vectors'],rows,vectors,ridge);fitted[ridge]=adapter
        for strength in embedding_adapter.GRID['strength']:
            metrics=embedding_adapter.measure(validation,query_cache['vectors'],rows,vectors,adapter,strength)
            candidates.append({'ridge':ridge,'strength':strength,**{k:v for k,v in metrics.items() if k!='per_query'}})
    selected=max(candidates,key=lambda c:(c['mrr_at_10'],c['known_positive_recall_at_5'],c['hit_at_1'],-c['strength'],c['ridge']))
    adapter=dict(fitted[selected['ridge']],strength=selected['strength'],model=query_cache['model'],corpus_fingerprint=fingerprint)
    Path(path).write_text(json.dumps(adapter)+'\n')
    return {'grid':embedding_adapter.GRID,'validation_candidates':candidates,'selected':selected,
        'adapter_sha256':sha(adapter),'scope':'Query adapter only; provider encoder and documents frozen. Synthetic labels; no production promotion from fitting alone.'}


def run_comparison(dataset,query_cache,layouts,phase,freeze_path,output,adapter_path=None):
    freeze_path,output=Path(freeze_path),Path(output)
    embedding_adapter.validate_splits(dataset['cases'])
    if output.exists():raise ValueError('Report exists; never overwrite a measured split.')
    if phase=='validation':
        if freeze_path.exists():raise ValueError('Selection already frozen.')
        cases=[c for c in dataset['cases'] if c['split']=='validation']
        reports=evaluate(cases,query_cache,layouts);selected=choose(reports)
        freeze={'selected_representation':selected,'dataset_sha256':sha(dataset),'embedding_model':query_cache['model'],
            'layout_fingerprints':{name:reports[name]['corpus_fingerprint'] for name in layouts},
            'selection_rule':'Validation Recall@5, MRR@10, fewer vectors; no test ranks observed.',
            'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'created_at':dt.datetime.now(dt.timezone.utc).isoformat()}
        if adapter_path:
            reports['query_adapter_validation']=prepare_query_adapter(dataset,query_cache,layouts[selected],adapter_path)
            freeze['adapter_sha256']=reports['query_adapter_validation']['adapter_sha256']
            freeze['adapter_application_enabled']=False
        freeze_path.parent.mkdir(parents=True,exist_ok=True);freeze_path.write_text(json.dumps(freeze,indent=2)+'\n')
    elif phase=='test':
        freeze=json.loads(freeze_path.read_text())
        if freeze['dataset_sha256']!=sha(dataset) or freeze['embedding_model']!=query_cache['model'] or freeze['code_sha256']!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():raise ValueError('Frozen cases/model/code changed.')
        for name,paths in layouts.items():
            if rag_pilot.passages(paths['db'])[1]!=freeze['layout_fingerprints'][name]:raise ValueError('Frozen layout changed.')
        cases=[c for c in dataset['cases'] if c['split']=='test']
        if freeze.get('adapter_sha256'):
            if not adapter_path:raise ValueError('Frozen adapter required.')
            adapter=json.loads(Path(adapter_path).read_text())
            if sha(adapter)!=freeze['adapter_sha256']:raise ValueError('Frozen adapter changed.')
        reports=evaluate(cases,query_cache,layouts)
        if freeze.get('adapter_sha256'):
            chosen=freeze['selected_representation'];rows,_,_=rag_pilot.passages(layouts[chosen]['db'])
            vectors=embedding_adapter.document_vectors(rows,layouts[chosen]['cache'],query_cache['model'])
            metrics=embedding_adapter.measure(cases,query_cache['vectors'],rows,vectors,adapter,adapter['strength'])
            reports['query_adapter']={'parent_representation':chosen,'metrics':metrics,'application_adapter_enabled':False,
                'uncertainty':embedding_adapter.paired_uncertainty(reports[chosen]['metrics']['per_query'],metrics['per_query'])}
    else:raise ValueError('Unknown phase.')
    result={'phase':phase,'queries':len(cases),'selected_representation_before_test':freeze['selected_representation'],
        'reports':reports,'label_notice':dataset['label_notice'],
        'interpretation':'Known-positive source recovery only; no global quality/market validation claim. Test results never replace frozen selection.'}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['build','freeze','generate','index','evaluate'])
    parser.add_argument('--catalogue',type=Path,default=ROOT/'runtime/researchbridge.db')
    parser.add_argument('--windows',type=Path,default=ROOT/'runtime/expanded/rag_pilot_engage.db')
    parser.add_argument('--full',type=Path,default=ROOT/'runtime/expanded/full_abstract.db')
    parser.add_argument('--cache',type=Path,default=ROOT/'runtime/expanded/rag_embeddings.db')
    parser.add_argument('--specification',type=Path,default=ROOT/'data/expanded/strategy_query_specification.json')
    parser.add_argument('--cases',type=Path,default=ROOT/'data/expanded/strategy_queries.json')
    parser.add_argument('--query-cache',type=Path,default=ROOT/'runtime/expanded/strategy_query_embeddings.json')
    parser.add_argument('--phase',choices=['validation','test'],default='validation')
    parser.add_argument('--selection',type=Path,default=ROOT/'data/expanded/strategy_selection.json')
    parser.add_argument('--report',type=Path)
    parser.add_argument('--adapter',type=Path,help='Optional query-adapter artifact, trained/selected on train/validation before test.')
    args=parser.parse_args()
    if args.action=='build':result=build_full_abstract(args.catalogue,args.windows,args.full)
    elif args.action=='freeze':
        if args.specification.exists():raise ValueError('Specification exists; preserve the freeze.')
        result=freeze_specification(args.windows,ROOT/'runtime/rag_pilot.db',ROOT/'data/evaluation/embedding_adaptation_cases.json',ROOT/'data/expanded/academic_manifest_engage.json')
        args.specification.parent.mkdir(parents=True,exist_ok=True);args.specification.write_text(json.dumps(result,indent=2)+'\n')
    elif args.action=='generate':
        if args.cases.exists():raise ValueError('Cases exist; preserve them.')
        result=prepare_embedding_adaptation.generate_queries(json.loads(args.specification.read_text()))
        args.cases.parent.mkdir(parents=True,exist_ok=True);args.cases.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    elif args.action=='index':
        result={name:rag_pilot.index_embeddings(db,args.cache,32) for name,db in [('full_abstract',args.full),('sliding_window',args.windows)]}
        embedding_adapter.build_query_cache(json.loads(args.cases.read_text()),args.query_cache)
    else:
        layouts={'full_abstract':{'db':args.full,'cache':args.cache},'sliding_window':{'db':args.windows,'cache':args.cache}}
        result=run_comparison(json.loads(args.cases.read_text()),json.loads(args.query_cache.read_text()),layouts,args.phase,args.selection,args.report or ROOT/('reports/embedding_strategy_'+args.phase+'.json'),args.adapter)
    print(json.dumps({k:v for k,v in result.items() if k not in ('projects','cases','reports')},indent=2))


if __name__=='__main__':main()
