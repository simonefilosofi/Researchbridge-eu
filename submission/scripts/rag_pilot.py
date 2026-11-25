"""Cached embedding (semantic) and BM25 retrieval over the frozen academic project corpus."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3

try:
    from .openai_client import embed, load_environment, normalise
except ImportError:
    from openai_client import embed, load_environment, normalise

ROOT=Path(__file__).resolve().parent.parent
try:
    from .evidence_paths import PILOT as DEFAULT_DB, EMBEDDINGS as DEFAULT_CACHE
except ImportError:
    from evidence_paths import PILOT as DEFAULT_DB, EMBEDDINGS as DEFAULT_CACHE








def passages(db_path):
    path=Path(db_path).resolve()
    if not path.is_file():
        raise FileNotFoundError('Pilot database missing. Run scripts/prepare_rag_pilot.py first.')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as conn:
        conn.row_factory=sqlite3.Row
        rows=[dict(r) for r in conn.execute('SELECT rowid,* FROM passages ORDER BY id')]
        fingerprint=conn.execute("SELECT value FROM metadata WHERE key='corpus_fingerprint'").fetchone()[0]
        as_of=conn.execute("SELECT value FROM metadata WHERE key='as_of'").fetchone()[0]
    for row in rows:
        row['participants']=json.loads(row.pop('participants_json'))
    return rows,fingerprint,as_of


def cache_connection(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(path)
    conn.execute('''CREATE TABLE IF NOT EXISTS embeddings(
        model TEXT, content_hash TEXT, vector_json TEXT, dimensions INTEGER,
        PRIMARY KEY(model,content_hash))''')
    return conn


def document_text(row):
    return row['title']+'\n'+row['text']


def content_key(text):
    return hashlib.sha256(text.encode()).hexdigest()




def retrieve(query,method='semantic',db_path=DEFAULT_DB,cache_path=DEFAULT_CACHE,limit=5,timeout=90):
    if not query.strip() or len(query)>4000 or not 1<=limit<=8:
        raise ValueError('Use a nonempty query of at most 4,000 characters and a limit of 1–8.')
    rows,fingerprint,as_of=passages(db_path)
    mapping={r['id']:r for r in rows};usage={};model=None
    if method=='bm25':
        terms=list(dict.fromkeys(re.findall(r'\w+',query.casefold())))[:64]
        match=' OR '.join('"'+t+'"' for t in terms)
        if not match:
            ranked=[]
        else:
            with closing(sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)) as conn:
                ranked=[(i,-score) for i,score in conn.execute('''SELECT p.id,bm25(passage_search,3.0,5.0,1.0)
                    FROM passage_search JOIN passages p ON p.rowid=passage_search.rowid
                    WHERE passage_search MATCH ? ORDER BY bm25(passage_search,3.0,5.0,1.0),p.id''',(match,))]
    elif method=='semantic':
        model=load_environment()['embedding_model']
        vectors=[]
        with closing(cache_connection(cache_path)) as conn:
            for row in rows:
                cached=conn.execute('SELECT vector_json FROM embeddings WHERE model=? AND content_hash=?',
                                    (model,content_key(document_text(row)))).fetchone()
                if cached is None:
                    raise RuntimeError('Pilot embedding cache is incomplete. Rebuild published evidence with refresh_data.py --force --rebuild, or index the initial legacy pilot before the first refresh.')
                vectors.append((row['id'],normalise(json.loads(cached[0]))))
        q_vectors,usage,_=embed([query],model,timeout=timeout);q=q_vectors[0]
        if any(len(v)!=len(q) for _,v in vectors):
            raise ValueError('Query/document embedding dimensions differ.')
        ranked=sorted([(i,sum(a*b for a,b in zip(q,v))) for i,v in vectors],key=lambda r:(-r[1],r[0]))
    else:
        raise ValueError('Unknown retrieval method.')
    selected=[];projects=set()
    for identifier,score in ranked:
        row=mapping[identifier]
        if row['project_id'] in projects:
            continue
        selected.append(dict(row,score=score));projects.add(row['project_id'])
        if len(selected)==limit:
            break
    return {'method':method,'embedding_model':model,'corpus_fingerprint':fingerprint,
            'as_of':as_of,'passages':selected,'query_embedding_usage':usage}
