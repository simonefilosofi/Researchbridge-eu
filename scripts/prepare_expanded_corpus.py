"""Prepare an isolated thematic academic corpus; no API calls or baseline edits."""
import argparse
from collections import defaultdict, deque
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
try:
    from .prepare_rag_pilot import chunks
except ImportError:
    from prepare_rag_pilot import chunks

ROOT = Path(__file__).resolve().parent.parent


def thematic_match(text, terms):
    text = ' ' + re.sub(r'[^a-z0-9]+', ' ', text.casefold()) + ' '
    return sum((' ' + re.sub(r'[^a-z0-9]+', ' ', term.casefold()) + ' ') in text for term in terms)


def select(rows, participants, config):
    """Round-robin countries inside each theme, then a seeded background fill."""
    target = config['target_projects']
    if not 20 <= target <= 10000:
        raise ValueError('Expansion size must be between 20 and 10000.')
    reasons = {}
    for sector in config['sectors']:
        groups = defaultdict(list)
        for identifier, project in rows.items():
            score = thematic_match(project['title']+' '+project['objective'], sector['selection_terms'])
            if not score:
                continue
            countries = sorted({p['country'] for p in participants[identifier] if p['country']})
            groups[countries[0] if countries else 'unknown'].append((-score, identifier))
        queues = {country: deque(i for _, i in sorted(entries)) for country, entries in groups.items()}
        count = 0
        while count < config['theme_quota'] and any(queues.values()):
            for country in sorted(queues):
                if not queues[country]:
                    continue
                identifier = queues[country].popleft()
                if identifier not in reasons and len(reasons) >= target:
                    continue
                reasons.setdefault(identifier, []).append('thematic_match:'+sector['id'])
                count += 1
                if count >= config['theme_quota']:
                    break
    remaining = sorted(set(rows)-set(reasons))
    for identifier in random.Random(config['seed']).sample(remaining, min(target-len(reasons), len(remaining))):
        reasons[identifier] = ['seeded_background']
    return reasons


def include_institutions(reasons, eligible, conn, registry):
    """Add every eligible exact-ID participation; never infer matches from names."""
    coverage = []
    for university in registry['universities']:
        all_projects, current = set(), set()
        for entity in university['cordis_entities']:
            for row in conn.execute('SELECT DISTINCT project_id,name,country,activity_type,ended FROM participations WHERE organisation_id=?', (entity['organisation_id'],)):
                if row['name'] != entity['source_name'] or row['country'] != university['country']:
                    raise ValueError('Institution registry differs from source name/country: '+university['id'])
                if row['activity_type'] != 'HES':
                    continue
                all_projects.add(row['project_id'])
                if row['project_id'] in eligible and str(row['ended'] or '').lower() != 'true':
                    current.add(row['project_id'])
        before = len(current & reasons.keys())
        for identifier in sorted(current):
            reasons.setdefault(identifier, []).append('institution_cohort:engage-eu:'+university['id'])
        coverage.append({'university_id':university['id'],'name':university['name'],
            'country':university['country'],'alliance_status':university['alliance_status'],
            'catalogue_projects_all_dates':len(all_projects),'eligible_current_projects':len(current),
            'already_selected_at_inclusion':before,'selected_project_ids':sorted(current),
            'coverage_status':'eligible_projects_included' if current else 'no_eligible_project_in_retained_catalogue'})
    return coverage


def prepare(source, target, manifest, config_path, institutions_path=None):
    source, target, manifest = map(Path, (source, target, manifest))
    protected = {ROOT/'runtime/researchbridge.db', ROOT/'runtime/rag_pilot.db', ROOT/'runtime/rag_embeddings.db'}
    if target.resolve() in {p.resolve() for p in protected} or target.resolve() == source.resolve():
        raise ValueError('Refusing to overwrite a baseline database.')
    config = json.loads(Path(config_path).read_text())
    with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        rows = {r['project_id']: dict(r) for r in conn.execute("""
            SELECT p.* FROM projects p WHERE p.start_date<=? AND p.end_date>=? AND p.status='SIGNED'
            AND p.objective!='' AND EXISTS(SELECT 1 FROM participations h WHERE h.project_id=p.project_id
              AND h.activity_type='HES' AND lower(coalesce(h.ended,''))!='true') ORDER BY p.project_id
            """, (config['as_of'], config['as_of']))}
        participants = defaultdict(list)
        for row in conn.execute("""SELECT DISTINCT project_id,name,country,role,ended FROM participations
                WHERE activity_type='HES' AND lower(coalesce(ended,''))!='true' ORDER BY project_id,country,name"""):
            data = dict(row); identifier = data.pop('project_id')
            if identifier in rows:
                participants[identifier].append(data)
        reasons = select(rows, participants, config)
        base_projects = set(reasons)
        registry = json.loads(Path(institutions_path).read_text()) if institutions_path else None
        institution_coverage = include_institutions(reasons, rows, conn, registry) if registry else []
    selected = sorted(reasons)
    document = {'version':'academic-expansion-1', 'as_of':config['as_of'], 'seed':config['seed'],
        'status':'prepared_unembedded_not_integrated', 'source_database':str(source.resolve()),
        'scope':'Thematic convenience sample plus seeded background; not representative European coverage.',
        'selection_rule':'Dated SIGNED project, non-ended HES participation; theme phrases and country round-robin, then seeded fill. HES is not verified university identity.',
        'no_evaluation_labels_used':True, 'config_sha256':hashlib.sha256(Path(config_path).read_bytes()).hexdigest(),
        'projects':[{'id':i,'objective_sha256':hashlib.sha256(rows[i]['objective'].encode()).hexdigest(),
                     'selection_reasons':reasons[i]} for i in selected]}
    if registry:
        document.update(version='academic-expansion-engage-1',
            institution_registry_sha256=hashlib.sha256(Path(institutions_path).read_bytes()).hexdigest(),
            institution_coverage=institution_coverage,
            scope=document['scope']+' All eligible direct ENGAGE.EU cohort projects added, beyond the base target.',
            selection_rule=document['selection_rule']+' Then add every exact-ID/country/name-matched eligible cohort project; no theme quota applies to the cohort.')
    fingerprint = hashlib.sha256(json.dumps(document,sort_keys=True).encode()).hexdigest()
    document['corpus_fingerprint'] = fingerprint
    target.parent.mkdir(parents=True,exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=target.parent,suffix='.db'); os.close(handle)
    try:
        with closing(sqlite3.connect(temporary)) as db:
            db.executescript("""
                CREATE TABLE passages(id TEXT UNIQUE,project_id TEXT,title TEXT,acronym TEXT,text TEXT,
                    source_url TEXT,source_updated_at TEXT,start_date TEXT,end_date TEXT,participants_json TEXT,
                    char_start INTEGER,char_end INTEGER,content_hash TEXT);
                CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
                CREATE VIRTUAL TABLE passage_search USING fts5(title,acronym,text,
                    content='passages',content_rowid='rowid',tokenize='unicode61 remove_diacritics 2');
            """)
            with db:
                for identifier in selected:
                    p = rows[identifier]
                    for position,(left,right,text) in enumerate(chunks(p['objective'])):
                        digest=hashlib.sha256(text.encode()).hexdigest()
                        db.execute('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                            (f'project:{identifier}:objective:{position}:{digest[:12]}', identifier,p['title'],p['acronym'],text,
                             p['source_url'],p['updated_at'],p['start_date'],p['end_date'],
                             json.dumps(participants[identifier],ensure_ascii=False),left,right,digest))
                db.execute("INSERT INTO passage_search(passage_search) VALUES('rebuild')")
                db.executemany('INSERT INTO metadata VALUES(?,?)', [('corpus_fingerprint',fingerprint),
                    ('as_of',config['as_of']),('created_at',dt.datetime.now(dt.timezone.utc).isoformat())])
            passages,characters=db.execute('SELECT count(*),sum(length(text)) FROM passages').fetchone()
        os.replace(temporary,target)
    finally:
        Path(temporary).unlink(missing_ok=True)
    countries=sorted({p['country'] for i in selected for p in participants[i] if p['country']})
    report={'projects':len(selected),'passages':passages,'source_characters':characters,
        'academic_participant_country_codes':countries,
        'institution_name_country_pairs':len({(p['name'],p['country']) for i in selected for p in participants[i]}),
        'theme_matched_projects':{s['id']:sum('thematic_match:'+s['id'] in reasons[i] for i in selected) for s in config['sectors']},
        'corpus_fingerprint':fingerprint,'status':document['status'],
        'notice':'No embeddings generated, agent integration or quality evaluation performed. Country codes describe retained HES participations in the source catalogue, not independently reverified locations. Counts are not verified universities or available collaborators.'}
    if registry:
        report.update(base_projects=len(base_projects),additional_cohort_projects=len(set(selected)-base_projects),
            engage_universities_with_eligible_projects=sum(bool(u['eligible_current_projects']) for u in institution_coverage),
            engage_unique_projects=len({i for u in institution_coverage for i in u['selected_project_ids']}))
    document['summary']=report
    manifest.parent.mkdir(parents=True,exist_ok=True)
    manifest.write_text(json.dumps(document,indent=2)+'\n')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-db',type=Path,default=ROOT/'runtime/researchbridge.db')
    parser.add_argument('--config',type=Path,default=ROOT/'data/expanded/sectors.json')
    parser.add_argument('--db',type=Path,default=ROOT/'runtime/expanded/rag_pilot.db')
    parser.add_argument('--manifest',type=Path,default=ROOT/'data/expanded/academic_manifest.json')
    parser.add_argument('--institutions',type=Path,help='Optional explicit institution-cohort registry; adds eligible projects beyond the thematic target.')
    args=parser.parse_args()
    print(json.dumps(prepare(args.source_db,args.db,args.manifest,args.config,args.institutions),indent=2))


if __name__=='__main__':
    main()
