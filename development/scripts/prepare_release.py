"""Provision the expanded course app using public sources and cached document vectors.

No API calls, credentials, user queries, drafts or application databases are exported.
Existing runtime files are never overwritten.
"""
import argparse,gzip,hashlib,json,os,sqlite3,tempfile,zipfile
from contextlib import closing
from pathlib import Path
try:
    from . import rag_pilot,guided_market_cache
except ImportError:
    import rag_pilot,guided_market_cache
ROOT=Path(__file__).resolve().parent.parent
ARCHIVE='data/release/academic_assets.zip';MANIFEST='data/release/academic_assets_manifest.json'
FILES=('full_abstract.db','rag_embeddings.db','industry_embeddings.json');MODEL='text-embedding-3-small'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def validate(folder,root):
    folder=Path(folder);root=Path(root);selection=json.loads((root/'data/expanded/strategy_selection.json').read_text())
    rows,fingerprint,_=rag_pilot.passages(folder/'full_abstract.db')
    if fingerprint!=selection['layout_fingerprints']['full_abstract']:raise ValueError('Academic corpus differs from the selected frozen representation.')
    with closing(sqlite3.connect((folder/'rag_embeddings.db').resolve().as_uri()+'?mode=ro',uri=True)) as db:
        for row in rows:
            v=db.execute('SELECT vector_json,dimensions FROM embeddings WHERE model=? AND content_hash=?',(MODEL,rag_pilot.content_key(rag_pilot.document_text(row)))).fetchone()
            if not v or v[1]!=1536 or len(json.loads(v[0]))!=1536:raise ValueError('Incomplete academic document vectors.')
    industry=json.loads((root/'data/expanded/industry_evidence.json').read_text());cache=json.loads((folder/'industry_embeddings.json').read_text())
    if cache['model']!=MODEL:raise ValueError('Industry embedding model mismatch.')
    try:
        from .industry_knowledge import IndustryKnowledge
    except ImportError:
        from industry_knowledge import IndustryKnowledge
    for record in industry['records']:
        key=hashlib.sha256(IndustryKnowledge.input_text(record).encode()).hexdigest()
        if len(cache['vectors'].get(key,[]))!=1536:raise ValueError('Incomplete industry document vectors.')
    return {'projects':len({r['project_id'] for r in rows}),'document_vectors':len(rows),'industry_notes':len(industry['records']),'corpus_fingerprint':fingerprint}
def export(root=ROOT):
    root=Path(root);folder=root/'runtime/expanded';target=root/ARCHIVE;target.parent.mkdir(parents=True,exist_ok=True)
    rows,_,_=rag_pilot.passages(folder/'full_abstract.db')
    with tempfile.TemporaryDirectory() as work:
        stage=Path(work)
        with closing(sqlite3.connect((folder/'full_abstract.db').resolve().as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(stage/'full_abstract.db')) as dst:
            names={r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if any(n not in ('passages','metadata') and not n.startswith('passage_search') for n in names):raise ValueError('Unexpected tables; do not export private application state.')
            src.backup(dst)
        with closing(sqlite3.connect((folder/'rag_embeddings.db').resolve().as_uri()+'?mode=ro',uri=True)) as src,closing(rag_pilot.cache_connection(stage/'rag_embeddings.db')) as dst:
            for row in rows:
                key=rag_pilot.content_key(rag_pilot.document_text(row));v=src.execute('SELECT * FROM embeddings WHERE model=? AND content_hash=?',(MODEL,key)).fetchone()
                if v is None:raise ValueError('Required document vector missing.')
                dst.execute('INSERT OR IGNORE INTO embeddings VALUES(?,?,?,?)',v)
            dst.commit()
        cache=json.loads((folder/'industry_embeddings.json').read_text())
        industry=json.loads((root/'data/expanded/industry_evidence.json').read_text())
        keys=[hashlib.sha256((r['title']+'\n'+r['text']).encode()).hexdigest() for r in industry['records']]
        (stage/'industry_embeddings.json').write_text(json.dumps({'model':cache['model'],'vectors':{k:cache['vectors'][k] for k in keys},'calls':0},sort_keys=True))
        report=validate(stage,root)
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
            for name in FILES:
                info=zipfile.ZipInfo(name,date_time=(2026,11,22,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;archive.writestr(info,(stage/name).read_bytes())
        report.update(archive_sha256=sha(target),files={n:sha(stage/n) for n in FILES},embedding_model=MODEL,dimensions=1536,strategy_selection_sha256=sha(root/'data/expanded/strategy_selection.json'),industry_evidence_sha256=sha(root/'data/expanded/industry_evidence.json'),contains_user_queries=False,contains_application_state=False,contains_credentials=False,policy='Selected public document corpus and existing document vectors only. Original vector JSON preserved; no API calls or renewed indexing.')
        (root/MANIFEST).write_text(json.dumps(report,indent=2)+'\n');return report

def restore(root=ROOT):
    root=Path(root);folder=root/'runtime/expanded';missing=[n for n in FILES if not (folder/n).exists()]
    if not missing:return []
    if not (root/MANIFEST).exists():raise ValueError('Release assets missing. Obtain the tracked data/release package.')
    manifest=json.loads((root/MANIFEST).read_text());archive=root/ARCHIVE
    if sha(archive)!=manifest['archive_sha256'] or sha(root/'data/expanded/strategy_selection.json')!=manifest['strategy_selection_sha256'] or sha(root/'data/expanded/industry_evidence.json')!=manifest['industry_evidence_sha256']:raise ValueError('Release asset checksum mismatch.')
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='academic-restore-',dir=folder.parent) as work:
        stage=Path(work)
        with zipfile.ZipFile(archive) as package:
            if sorted(package.namelist())!=sorted(FILES):raise ValueError('Unexpected archive members.')
            for name in FILES:
                (stage/name).write_bytes(package.read(name))
                if sha(stage/name)!=manifest['files'][name]:raise ValueError('Academic asset checksum mismatch.')
        validate(stage,root);restored=[]
        for name in missing:
            try:os.link(stage/name,folder/name);restored.append(name)
            except FileExistsError:pass
        return restored

def setup(root=ROOT):
    restored=restore(root);market=guided_market_cache.restore(root);report=validate(Path(root)/'runtime/expanded',root)
    report.update(restored_academic_files=restored,restored_market_index=market,api_calls=0)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['export','restore','check']);a=p.parse_args()
    print(json.dumps(export() if a.action=='export' else setup() if a.action=='restore' else validate(ROOT/'runtime/expanded',ROOT),indent=2))
