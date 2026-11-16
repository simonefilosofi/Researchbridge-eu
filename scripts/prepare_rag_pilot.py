"""Freeze a small passage corpus for a fair BM25/embedding RAG comparison."""
import argparse
from contextlib import closing
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parent.parent


def chunks(text, size=220, overlap=35):
    """Return exact source substrings and offsets, preserving original punctuation."""
    words = list(re.finditer(r'\S+', text))
    for start in range(0, len(words), size - overlap):
        end = min(start + size, len(words))
        left, right = words[start].start(), words[end - 1].end()
        yield left, right, text[left:right]
        if end == len(words):
            break


def prepare(source, target, manifest, cases, size=250):
    if size < 20 or size > 500:
        raise ValueError('Pilot size must be between 20 and 500 projects.')
    specification = json.loads(Path(cases).read_text())
    as_of = specification['as_of']
    with closing(sqlite3.connect(Path(source).resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        eligible = {r['project_id']: dict(r) for r in conn.execute('''
            SELECT p.* FROM projects p WHERE p.start_date<=? AND p.end_date>=? AND p.status='SIGNED'
            AND p.objective!='' AND EXISTS(SELECT 1 FROM participations h
              WHERE h.project_id=p.project_id AND h.activity_type='HES' AND lower(coalesce(h.ended,''))!='true')
            ORDER BY p.project_id''', (as_of, as_of))}
        reasons = {}
        for case in specification['cases']:
            for key in ('expected_candidate_ids', 'known_distractor_ids'):
                for identifier in case.get(key, []):
                    if identifier not in eligible:
                        raise ValueError('Labelled project is absent or ineligible: ' + identifier)
                    reasons.setdefault(identifier, []).append('development_label:' + case['id'])
            if case.get('query'):
                tokens = re.findall(r'\w+', case['query'].casefold())
                query = ' OR '.join('"' + t + '"' for t in tokens)
                for row in conn.execute('''SELECT p.project_id FROM project_search
                    JOIN projects p ON p.rowid=project_search.rowid WHERE project_search MATCH ?
                    ORDER BY bm25(project_search,3.0,5.0,1.0,2.0),p.project_id LIMIT 40''', (query,)):
                    if row['project_id'] in eligible:
                        reasons.setdefault(row['project_id'], []).append('lexical_neighbour:' + case['id'])
        if len(reasons) > size:
            raise ValueError('Pilot too small for labelled seeds and lexical neighbours.')
        remaining = sorted(set(eligible) - set(reasons))
        for identifier in random.Random(20261116).sample(remaining, min(size-len(reasons), len(remaining))):
            reasons[identifier] = ['seeded_background_sample']
        selected = sorted(reasons)
        participants = {i: [dict(r) for r in conn.execute('''
            SELECT DISTINCT name,country,role,ended FROM participations
            WHERE project_id=? AND activity_type='HES' ORDER BY country,name''', (i,))] for i in selected}
        built = conn.execute("SELECT value FROM metadata WHERE key='built_at'").fetchone()[0]
    manifest_data = {'as_of': as_of, 'seed': 20261116, 'source_database_built_at': built,
                     'scope': 'Development pilot enriched with labelled seeds and lexical neighbours plus seeded background; not representative or held out.',
                     'selection_rule': 'Eligibility uses source dates, SIGNED status and a non-ended HES participation. BM25 and vector retrieval both search every frozen pilot passage.',
                     'chunk_words': 220, 'overlap_words': 35,
                     'projects': [{'id': i, 'objective_sha256': hashlib.sha256(eligible[i]['objective'].encode()).hexdigest(),
                                   'selection_reasons': reasons[i]} for i in selected]}
    fingerprint = hashlib.sha256(json.dumps(manifest_data, sort_keys=True).encode()).hexdigest()
    manifest_data['corpus_fingerprint'] = fingerprint
    target, manifest = Path(target), Path(manifest)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=target.parent, suffix='.db')
    os.close(handle)
    db = None
    try:
        db = sqlite3.connect(temporary)
        db.executescript('''
            CREATE TABLE passages(id TEXT UNIQUE, project_id TEXT, title TEXT, acronym TEXT, text TEXT,
                source_url TEXT, source_updated_at TEXT, start_date TEXT, end_date TEXT,
                participants_json TEXT, char_start INTEGER, char_end INTEGER, content_hash TEXT);
            CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
            CREATE VIRTUAL TABLE passage_search USING fts5(title,acronym,text,
                content='passages',content_rowid='rowid',tokenize='unicode61 remove_diacritics 2');
        ''')
        with db:
            for identifier in selected:
                p = eligible[identifier]
                for position, (left,right,text) in enumerate(chunks(p['objective'])):
                    digest = hashlib.sha256(text.encode()).hexdigest()
                    passage_id = f'project:{identifier}:objective:{position}:{digest[:12]}'
                    db.execute('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                               (passage_id,identifier,p['title'],p['acronym'],text,p['source_url'],p['updated_at'],
                                p['start_date'],p['end_date'],json.dumps(participants[identifier],ensure_ascii=False),left,right,digest))
            db.execute("INSERT INTO passage_search(passage_search) VALUES('rebuild')")
            db.executemany('INSERT INTO metadata VALUES(?,?)', [('corpus_fingerprint',fingerprint),('as_of',as_of),
                            ('created_at',dt.datetime.now(dt.timezone.utc).isoformat())])
        count = db.execute('SELECT count(*) FROM passages').fetchone()[0]
        characters = db.execute('SELECT sum(length(text)) FROM passages').fetchone()[0]
        db.close(); db = None
        os.replace(temporary,target)
        manifest.parent.mkdir(parents=True,exist_ok=True)
        manifest.write_text(json.dumps(manifest_data,indent=2)+'\n')
        return {'projects':len(selected),'passages':count,'source_characters':characters,
                'rough_tokens_characters_divided_by_four':round(characters/4),
                'token_estimate_warning':'Heuristic only; actual model token counts must be measured.',
                'corpus_fingerprint':fingerprint}
    finally:
        if db is not None:
            db.close()
        Path(temporary).unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-db',type=Path,default=ROOT/'runtime/researchbridge.db')
    p.add_argument('--db',type=Path,default=ROOT/'runtime/rag_pilot.db')
    p.add_argument('--manifest',type=Path,default=ROOT/'data/evaluation/rag_pilot_manifest.json')
    p.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/development_cases.json')
    p.add_argument('--size',type=int,default=250)
    a=p.parse_args()
    try:
        print(json.dumps(prepare(a.source_db,a.db,a.manifest,a.cases,a.size),indent=2))
    except (OSError,ValueError,KeyError,sqlite3.Error) as e:
        p.exit(1,f'Pilot preparation failed: {e}\n')


if __name__=='__main__':
    main()
