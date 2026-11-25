"""Restore and search the frozen market index shipped with the submission.

Runtime subset of the development module ``expand_market_corpus``: the code that
built the index from web evidence stays in ``development/``. The index restored
here is the published snapshot under ``data/market/``.
"""
import argparse
import collections
import gzip
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_NAME = 'market_discovery_expanded.db'


def write_gzip(path, rows):
    with Path(path).open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as out:
        for row in rows:
            out.write((json.dumps(row, ensure_ascii=False, separators=(',',':')) + '\n').encode())


def read_gzip(path):
    with gzip.open(path, 'rt') as f:
        for line in f:
            yield json.loads(line)




def create_database(path, records, sources, report, project_passages):
    """Write a new index first, then atomically replace only this derived database."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.building.db')
    if temporary.exists():
        temporary.unlink()
    with closing(sqlite3.connect(temporary)) as db:
        db.executescript('CREATE TABLE entities(market_id TEXT PRIMARY KEY,record_json TEXT); CREATE TABLE sources(source_id TEXT PRIMARY KEY,record_json TEXT); CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT); CREATE VIRTUAL TABLE passages USING fts5(market_id UNINDEXED,source_id UNINDEXED,evidence_kind UNINDEXED,text,tokenize="porter unicode61 remove_diacritics 2");')
        for record in records:
            db.execute('INSERT INTO entities VALUES(?,?)',(record['market_id'],json.dumps(record,ensure_ascii=False)))
            if record['evidence_level'] != 'project_participation_only':
                db.execute('INSERT INTO passages VALUES(?,?,?,?)',(record['market_id'],record['description_source_id'],'organisation_description',record['display_name']+'\n'+record['description']))
        db.executemany('INSERT INTO sources VALUES(?,?)',((sid,json.dumps(s,ensure_ascii=False)) for sid,s in sources.items()))
        db.executemany('INSERT INTO passages VALUES(?,?,?,?)',project_passages)
        db.execute('INSERT INTO metadata VALUES(?,?)',('report',json.dumps(report)))
        db.commit()
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Expanded index failed integrity check')
    temporary.replace(path)



def restore(root=ROOT, database=None):
    root = Path(root); data = root/'data/market'; report = json.loads((data/'expanded_matching_snapshot.json').read_text())
    records = list(read_gzip(data/'expanded_matching_entities.jsonl.gz')); sources = {s['id']:s for s in read_gzip(data/'expanded_matching_sources.jsonl.gz')}
    if len(records) != report['searchable_organisations'] or len({r['market_id'] for r in records}) != len(records):
        raise ValueError('Expanded corpus count/identity mismatch')
    mids={r['market_id'] for r in records}
    if len(sources)!=report['sources']:raise ValueError('Expanded source count mismatch')
    for record in records:
        if record['description_source_id'] not in sources or any(s not in sources for s in record['source_ids']):
            raise ValueError('Missing expanded description/contact source')
        if any(c['source_id'] not in sources for c in record['contacts']):raise ValueError('Missing contact provenance')
    passages=[]
    for p in read_gzip(data/'expanded_matching_passages.jsonl.gz'):
        if p['market_id'] not in mids or p['source_id'] not in sources or p['kind']!='project_participation':
            raise ValueError('Invalid project evidence reference')
        passages.append((p['market_id'],p['source_id'],p['kind'],p['text']))
    if len(passages)!=report['project_passages']:raise ValueError('Expanded passage count mismatch')
    create_database(database or root/'runtime'/DB_NAME,records,sources,report,passages)
    return report


# Recommendation eligibility is independent of the size of the retained catalogue.
RECOMMENDATION_FILTER = """ AND market_id IN (
    SELECT e.market_id FROM entities e
    WHERE json_extract(e.record_json,'$.evidence_level') IN ('reviewed_description','automatically_source_checked_description')
    AND EXISTS (SELECT 1 FROM json_each(e.record_json,'$.contacts') c
        JOIN sources s ON s.source_id=json_extract(c.value,'$.source_id')
        WHERE json_extract(c.value,'$.kind')='email'
        AND length(trim(json_extract(c.value,'$.value')))>0))"""


def recommendation_eligible(record):
    return (record.get('evidence_level','reviewed_description') in ('reviewed_description','automatically_source_checked_description')
            and bool(record.get('description','').strip())
            and any(c.get('kind')=='email' and c.get('value','').strip() and c.get('source_id') for c in record.get('contacts',[])))


def summary(database):
    with closing(sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        report=json.loads(db.execute("SELECT value FROM metadata WHERE key='report'").fetchone()[0])
        rows=db.execute("SELECT json_extract(record_json,'$.evidence_level'),count(*) FROM entities WHERE 1=1"+RECOMMENDATION_FILTER+" GROUP BY 1").fetchall()
        report['recommendable_evidence_levels']=dict(rows)
        report['recommendable_organisations']=sum(n for _,n in rows)
        return report


def search(database, query, limit=8, require_contact=False, purpose='collaboration'):
    if not 1 <= limit <= 20:
        raise ValueError('Use limit 1-20')
    stop = set('research project projects partners partner collaboration collaborate looking seek seeking european europe methods work need want'.split())
    terms = list(dict.fromkeys(t for t in re.findall(r'[^\W_]+',query.casefold()) if t not in stop))[:24]
    if not terms:
        return []
    expression = ' OR '.join('"'+t+'"' for t in terms)
    with closing(sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        funding_filter=" AND market_id IN (SELECT market_id FROM entities WHERE json_extract(record_json,'$.entity_type') LIKE '%investor%')" if purpose=='funding' else ''
        if require_contact:funding_filter+=RECOMMENDATION_FILTER
        rows = db.execute('SELECT market_id,source_id,evidence_kind,text,bm25(passages) FROM passages WHERE passages MATCH ?'+funding_filter+' ORDER BY bm25(passages) LIMIT 240',(expression,)).fetchall()
        description_rows = db.execute('SELECT market_id,source_id,evidence_kind,text,bm25(passages) FROM passages WHERE passages MATCH ? AND evidence_kind=?'+funding_filter+' ORDER BY bm25(passages) LIMIT 80',(expression,'organisation_description')).fetchall()
        rows = sorted({(r[0],r[1]):r for r in rows+description_rows}.values(),key=lambda r:r[4])
        groups = collections.OrderedDict()
        for mid,sid,kind,text,score in rows:
            item = groups.setdefault(mid,{'sources':[],'score':score,'organisation_hit':False})
            if len(item['sources']) < 3:
                item['sources'].append((sid,kind,text))
            item['organisation_hit'] |= kind == 'organisation_description'
        descriptions = []; leads = []
        for mid,item in groups.items():
            record = json.loads(db.execute('SELECT record_json FROM entities WHERE market_id=?',(mid,)).fetchone()[0])
            # Only an inspected explicit investor role qualifies for funding filtering.
            if purpose == 'funding' and 'investor' not in record['entity_type']:
                continue
            selected = [sid for sid,_,_ in item['sources']]
            used = set(record['source_ids']+selected)
            record['source_ids'] = sorted(used)
            source_records = {sid:json.loads(db.execute('SELECT record_json FROM sources WHERE source_id=?',(sid,)).fetchone()[0]) for sid in used}
            project_hits = [source_records[sid] for sid,kind,_ in item['sources'] if kind == 'project_participation'][:2]
            refs = {p['source_id']:p for p in record['project_links']}
            record['project_links'] = [refs[p['id']] for p in project_hits if p['id'] in refs]
            if record['evidence_level'] == 'project_participation_only' and project_hits:
                record['description_source_id'] = project_hits[0]['id']; record['description_source_url'] = project_hits[0]['url']
                record['contacts'] = [{'kind':'official_page','value':project_hits[0]['url'],'purpose':'Consortium source page for further contact research','scope':'Not an organisation-specific contact route or approved recipient.','source_id':project_hits[0]['id']}]
            if project_hits:
                record['description'] += '\n\nCONSORTIUM PROJECT EVIDENCE (not organisation-specific capability):\n'+'\n\n'.join(p['title']+'\n'+p['excerpt'][:1600] for p in project_hits)
            result = {'entity':record,'bm25_score':item['score'],'source_records':source_records}
            (descriptions if item['organisation_hit'] else leads).append(result)
        # Reserve room for organisation-level evidence without concealing project leads.
        chosen = descriptions[:max(1,limit//2)] + leads[:limit-len(descriptions[:max(1,limit//2)])]
        used = {x['entity']['market_id'] for x in chosen}
        chosen.extend(x for x in descriptions+leads if x['entity']['market_id'] not in used and len(chosen) < limit)
        return chosen


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('action',choices=['restore','search']); p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--db',type=Path); p.add_argument('--query',default=''); a = p.parse_args()
    result = restore(a.root,a.db) if a.action == 'restore' else search(a.db or a.root/'runtime'/DB_NAME,a.query)
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__ == '__main__':
    main()
