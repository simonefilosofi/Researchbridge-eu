"""Recover source-listed market evidence, audit current links, and stage typed RAG passages.

Offline only. Source-listed URLs/forms are not verified mailboxes or investment evidence.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    return db


def web_url(value):
    value = (value or '').strip()
    parsed = urlsplit(value)
    return value if parsed.scheme in ('https', 'http') and parsed.hostname and not parsed.username else None


def audit_links(market, catalogue, as_of):
    dt.date.fromisoformat(as_of)
    projects = {r['project_id']: dict(r) for r in catalogue.execute('SELECT * FROM projects')}
    academic = {r['id']: dict(r) for r in market.execute('SELECT * FROM academics')}
    private = {r['id']: dict(r) for r in market.execute('SELECT * FROM market_candidates')}
    participants = set()
    for r in catalogue.execute("SELECT * FROM participations WHERE lower(coalesce(ended,''))!='true'"):
        participants.add((r['project_id'], r['organisation_id'], r['name'], r['country'], r['activity_type'], r['role']))
    invalid = []
    count = 0
    for link in market.execute('SELECT * FROM links'):
        count += 1
        p = projects.get(link['project_id'])
        valid = bool(p and p['status'] == 'SIGNED' and p['start_date'] <= as_of <= p['end_date'] and p['objective'].strip())
        for side, entities, types in [('academic', academic, {'HES', 'REC'}), ('market', private, {'PRC'})]:
            entity = entities[link[side + '_id']]
            evidence = json.loads(link[side + '_participations_json'])
            valid = valid and bool(evidence)
            for item in evidence:
                expected = (link['project_id'], entity['organisation_id'], item['name'], entity['country'], item['activity_type'], item['role'])
                valid = valid and item['activity_type'] in types and str(item['ended']).lower() != 'true' and expected in participants
        valid = valid and link['academic_id'] != link['market_id']
        if not valid: invalid.append([link['academic_id'], link['market_id'], link['project_id']])
    orphaned = market.execute('SELECT count(*) FROM market_candidates m WHERE NOT EXISTS(SELECT 1 FROM links l WHERE l.market_id=m.id)').fetchone()[0]
    return {'as_of': as_of, 'checked_links': count, 'invalid_links': len(invalid), 'invalid_examples': invalid[:10], 'candidates_without_current_academic_link': orphaned,
            'meaning': 'Scheduled ongoing in retained source snapshot; not independent confirmation of current activity.'}


def build(market_path, catalogue_path, raw_dir, target, reviews_path=None, as_of='2026-11-18'):
    target = Path(target)
    if target.exists(): raise ValueError('Use a new output database; source and prior snapshots must remain intact.')
    with closing(connect(market_path)) as market, closing(connect(catalogue_path)) as catalogue:
        audit = audit_links(market, catalogue, as_of)
        if audit['invalid_links'] or audit['candidates_without_current_academic_link']: raise ValueError('Current academic link audit failed: ' + json.dumps(audit))
        target.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(target)) as db:
            market.backup(db)
            db.row_factory = sqlite3.Row
            db.executescript('''
            PRAGMA foreign_keys=ON;
            CREATE TABLE project_descriptions(project_id TEXT PRIMARY KEY,title TEXT,acronym TEXT,objective TEXT,keywords TEXT,start_date TEXT,end_date TEXT,status TEXT,source_updated_at TEXT,source_url TEXT);
            CREATE TABLE source_observations(id INTEGER PRIMARY KEY,market_id TEXT REFERENCES market_candidates(id),project_id TEXT,programme TEXT,role TEXT,ended TEXT,website TEXT,contact_form TEXT,address_json TEXT,finance_json TEXT,source_updated_at TEXT,source_archive TEXT,source_row_sha256 TEXT);
            CREATE INDEX observations_market ON source_observations(market_id);
            CREATE INDEX observations_project ON source_observations(project_id);
            CREATE TABLE entity_profiles(market_id TEXT PRIMARY KEY REFERENCES market_candidates(id),review_status TEXT,profile_json TEXT);
            CREATE TABLE evidence_sources(id TEXT PRIMARY KEY,source_json TEXT);
            CREATE VIRTUAL TABLE market_passages USING fts5(document_id UNINDEXED,market_id UNINDEXED,project_id UNINDEXED,evidence_kind UNINDEXED,source_url UNINDEXED,text);
            ''')
            by_id = {(r['organisation_id'], r['country']): r['id'] for r in market.execute('SELECT * FROM market_candidates') if r['organisation_id']}
            by_name = {(r['name'], r['country']): r['id'] for r in market.execute('SELECT * FROM market_candidates') if not r['organisation_id']}
            known_projects = {r['project_id']: dict(r) for r in catalogue.execute('SELECT * FROM projects')}
            archive_hashes = {}
            for filename, programme in [('cordis-horizon.zip', 'horizon_europe'), ('cordis-h2020.zip', 'horizon_2020'), ('cordis-fp7.zip', 'fp7')]:
                archive = Path(raw_dir) / filename
                if not archive.exists(): raise ValueError('Missing retained archive: ' + filename)
                archive_hashes[filename] = hashlib.sha256(archive.read_bytes()).hexdigest()
                with zipfile.ZipFile(archive) as z:
                    reader = csv.DictReader(io.TextIOWrapper(z.open('organization.csv'), encoding='utf-8-sig'), delimiter=';')
                    for row in reader:
                        country = {'UK': 'GB', 'EL': 'GR'}.get(row['country'], row['country'])
                        mid = by_id.get((row['organisationID'], country)) if row['organisationID'] else by_name.get((row['name'], country))
                        if not mid or row['projectID'] not in known_projects or row['activityType'] != 'PRC': continue
                        address = {k: row.get(k, '') for k in ['street', 'postCode', 'city', 'country']}
                        finance = {k: row.get(k, '') for k in ['ecContribution', 'netEcContribution', 'totalCost']}
                        finance['meaning'] = 'Reported EU contribution/cost fields in source units; not equity investment, cheque size or funding capacity.'
                        digest = hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                        db.execute('INSERT INTO source_observations VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?)', (mid, row['projectID'], programme, row['role'], row['endOfParticipation'], web_url(row.get('organizationURL')), web_url(row.get('contactForm')), json.dumps(address), json.dumps(finance), row.get('contentUpdateDate'), filename, digest))
            observed_projects = {r[0] for r in db.execute('SELECT DISTINCT project_id FROM source_observations')}
            observed_projects.update(r[0] for r in db.execute('SELECT project_id FROM projects'))
            for pid in sorted(observed_projects):
                p = known_projects[pid]
                db.execute('INSERT INTO project_descriptions VALUES(?,?,?,?,?,?,?,?,?,?)', tuple(p[k] for k in ['project_id','title','acronym','objective','keywords','start_date','end_date','status','updated_at','source_url']))
                # One shared project passage, joined through source_observations/links; never duplicate per academic pair.
                if p['objective'].strip():
                    text = f"Research project: {p['title']} ({p['acronym']}). Keywords: {p['keywords'] or ''}. Objective: {p['objective']}"
                    db.execute('INSERT INTO market_passages VALUES(?,?,?,?,?,?)', ('project:'+pid, '', pid, 'research_project_objective', p['source_url'], text))
            reviews = json.loads(Path(reviews_path).read_text()) if reviews_path else {'sources': [], 'profiles': []}
            sources = {s['id']: s for s in reviews['sources']}
            for sid, source in sources.items():
                if not web_url(source['url']) or not source.get('observed_at') or not source.get('excerpt') or not source.get('sha256'): raise ValueError('Incomplete source provenance: ' + sid)
                db.execute('INSERT INTO evidence_sources VALUES(?,?)', (sid,json.dumps(source,ensure_ascii=False)))
            reviewed = {p['market_id']: p for p in reviews['profiles']}
            if len(reviewed) != len(reviews['profiles']): raise ValueError('Duplicate reviewed profiles.')
            for mid in reviewed:
                if not market.execute('SELECT 1 FROM market_candidates WHERE id=?', (mid,)).fetchone(): raise ValueError('Reviewed profile lacks a current academic link: '+mid)
            for r in market.execute('SELECT * FROM market_candidates ORDER BY id'):
                mid = r['id']; profile = reviewed.get(mid)
                if profile:
                    refs = set(profile['source_ids'])
                    refs.update(c['source_id'] for c in profile['contacts'])
                    refs.update(profile.get('identity_source_ids', []))
                    refs.update([profile['description_source_id'], profile['remit_source_id']])
                    refs.update(x['source_id'] for x in profile.get('portfolio', []))
                    if not refs <= sources.keys(): raise ValueError('Unknown evidence source for '+mid)
                    if not profile['description'] or not profile['contacts'] or not profile.get('identity_note'): raise ValueError('Incomplete profile '+mid)
                    for c in profile['contacts']:
                        if c['kind'] not in ('email', 'official_page', 'official_form') or not c.get('purpose') or not c.get('scope'): raise ValueError('Missing contact role/scope')
                        if c['kind']=='email' and c['value'] not in sources[c['source_id']]['excerpt']: raise ValueError('Email is not in retained inspected source excerpt')
                    # Remit and entity identity are retained facts, not unconstrained generated summaries.
                    for field in ['description', 'remit']:
                        sid = profile[field + '_source_id']
                        db.execute('INSERT INTO market_passages VALUES(?,?,?,?,?,?)', ('entity:'+mid+':'+field,mid,'','organisation_'+field,sources[sid]['url'],profile[field]))
                    for i, item in enumerate(profile.get('portfolio', [])):
                        if item['relationship_type'] not in ('self_reported_portfolio_company','announced_investment','customer_case_study'): raise ValueError('Unsupported portfolio relationship')
                        db.execute('INSERT INTO market_passages VALUES(?,?,?,?,?,?)', (f'portfolio:{mid}:{i}',mid,'',item['relationship_type'],sources[item['source_id']]['url'],item['description']))
                    state = 'official_source_reviewed_contact_recheck_before_outreach'
                else:
                    profile = {'market_id':mid,'entity_type':'not_established','description':None,'contacts':[],'portfolio':[],'investment_mandate':'not_established','review_gaps':['official identity and description','purpose-specific contact','operating/investing remit','portfolio/case studies where relevant']}
                    state = 'source_discovered_enrichment_pending'
                db.execute('INSERT INTO entity_profiles VALUES(?,?,?)', (mid,state,json.dumps(profile,ensure_ascii=False)))
            report = {'link_audit':audit,'candidates':market.execute('SELECT count(*) FROM market_candidates').fetchone()[0],
                'candidates_with_source_website':db.execute("SELECT count(DISTINCT market_id) FROM source_observations WHERE website IS NOT NULL").fetchone()[0],
                'candidates_with_source_project_contact_form':db.execute('SELECT count(DISTINCT market_id) FROM source_observations WHERE contact_form IS NOT NULL').fetchone()[0],
                'candidates_without_raw_observations':db.execute('SELECT count(*) FROM market_candidates m WHERE NOT EXISTS(SELECT 1 FROM source_observations o WHERE o.market_id=m.id)').fetchone()[0],
                'source_observations':db.execute('SELECT count(*) FROM source_observations').fetchone()[0],
                'research_project_descriptions':db.execute('SELECT count(*) FROM project_descriptions').fetchone()[0],
                'research_objective_passages':db.execute("SELECT count(*) FROM market_passages WHERE evidence_kind='research_project_objective'").fetchone()[0],
                'official_source_reviewed_profiles':len(reviewed),'reviewed_email_contacts':sum(c['kind']=='email' for p in reviewed.values() for c in p['contacts']),
                'reviewed_portfolio_examples':sum(len(p.get('portfolio',[])) for p in reviewed.values()),
                'review_pending_candidates':market.execute('SELECT count(*) FROM market_candidates').fetchone()[0]-len(reviewed),
                'source_archive_sha256':archive_hashes,'dense_embeddings_created':0,'agent_integration':False,
                'notice':'Research objectives describe whole projects, not a private participant\'s individual capabilities or investment. Source forms may need portal login; availability and delivery untested. Official descriptions are self-reports; contacts require user review. FTS passages are staged, not deployed.'}
            db.execute('INSERT INTO metadata VALUES(?,?)',('enrichment_report',json.dumps(report)))
            db.commit()
            if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or db.execute('PRAGMA foreign_key_check').fetchall(): raise ValueError('Database checks failed')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--market',type=Path,default=ROOT/'runtime/market_catalogue.db')
    p.add_argument('--catalogue',type=Path,default=ROOT/'runtime/researchbridge.db')
    p.add_argument('--raw-dir',type=Path,default=ROOT/'data/raw')
    p.add_argument('--db',type=Path,default=ROOT/'runtime/market_profiles.db')
    p.add_argument('--reviews',type=Path)
    p.add_argument('--as-of',default='2026-11-18')
    p.add_argument('--report',type=Path)
    a=p.parse_args(); report=build(a.market,a.catalogue,a.raw_dir,a.db,a.reviews,a.as_of)
    if a.report: a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
