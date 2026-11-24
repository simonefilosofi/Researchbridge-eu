"""Portable public organisation/embedding cache; never exports user query vectors."""
import gzip,hashlib,json,os,sqlite3,tempfile
from contextlib import closing
from pathlib import Path

ARCHIVE='data/market/guided_market_index.sqlite.gz'
MANIFEST='data/market/guided_market_index_manifest.json'
MODEL='text-embedding-3-small'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def validate(path):
    with closing(sqlite3.connect(path)) as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Invalid market cache database.')
        texts=db.execute('SELECT text FROM entities').fetchall()
        if not texts:raise ValueError('Market cache has no organisation records.')
        for (text,) in texts:
            vector=db.execute('SELECT vector FROM vectors WHERE hash=? AND model=?',(hashlib.sha256(text.encode()).hexdigest(),MODEL)).fetchone()
            if not vector or len(vector[0])!=1536*4:raise ValueError('Incomplete market description embeddings.')
        if db.execute('SELECT count(*) FROM queries').fetchone()[0]:raise ValueError('Portable cache must not contain query vectors.')
        return len(texts)
def export(root):
    root=Path(root);target=root/ARCHIVE;target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)/'index.db'
        with closing(sqlite3.connect(root/'runtime/guided_market.db')) as src,closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst);dst.execute('DELETE FROM queries');dst.commit();dst.execute('VACUUM')
        count=validate(tmp)
        compressed=gzip.compress(tmp.read_bytes(),mtime=0);target.write_bytes(compressed)
        meta={'organisations':count,'embedding_model':MODEL,'dimensions':1536,'archive_sha256':sha(target),'uncompressed_sha256':sha(tmp),'source_archive_sha256':sha(root/'data/market/expanded_matching_entities.jsonl.gz'),'contains_user_queries':False,'policy':'Public sourced descriptions, contacts and organisation-only embeddings; no credentials or user requests.'}
        (root/MANIFEST).write_text(json.dumps(meta,indent=2)+'\n');return meta

def restore(root):
    root=Path(root);target=root/'runtime/guided_market.db'
    if target.exists():return False
    archive=root/ARCHIVE;manifest=root/MANIFEST
    if not archive.exists() or not manifest.exists():return False
    meta=json.loads(manifest.read_text())
    if sha(archive)!=meta['archive_sha256'] or sha(root/'data/market/expanded_matching_entities.jsonl.gz')!=meta['source_archive_sha256']:raise ValueError('Market cache/source checksum mismatch.')
    target.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='market-restore-',dir=target.parent);os.close(fd);tmp=Path(name)
    try:
        tmp.write_bytes(gzip.decompress(archive.read_bytes()))
        if sha(tmp)!=meta['uncompressed_sha256']:raise ValueError('Market cache checksum mismatch.')
        validate(tmp)
        # A concurrently created runtime database must never be replaced.
        try:os.link(tmp,target)
        except FileExistsError:return False
        return True
    finally:tmp.unlink(missing_ok=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['export','restore']);args=p.parse_args();root=Path(__file__).resolve().parent.parent
    print(json.dumps(export(root) if args.action=='export' else {'restored':restore(root)},indent=2))
