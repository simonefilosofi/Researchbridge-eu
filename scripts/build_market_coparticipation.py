"""Discover project-level academic/private-sector links across the retained catalogue."""
import argparse,datetime as dt,hashlib,json,sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
NOTICE="CORDIS-listed co-participation on a scheduled SIGNED project; not proof of a bilateral agreement, current activity, willingness, investment mandate or contact suitability. HES/REC/PRC are source classifications."


def key(row):
    if row['organisation_id']:return 'cordis:'+row['organisation_id']+':'+(row['country'] or '')
    return 'name:'+hashlib.sha256((row['name']+'|'+(row['country'] or '')).encode()).hexdigest()[:24]


def build(catalogue,corpus,target,as_of):
    catalogue,corpus,target=map(Path,(catalogue,corpus,target));dt.date.fromisoformat(as_of)
    if target.exists() or target.resolve() in (catalogue.resolve(),corpus.resolve()):raise ValueError('Use a new target; never overwrite source or prior databases.')
    with closing(sqlite3.connect(corpus.resolve().as_uri()+'?mode=ro',uri=True)) as corpus_db:
        expanded=defaultdict(set)
        for project,raw in corpus_db.execute('SELECT project_id,participants_json FROM passages'):
            for p in json.loads(raw):expanded[(p['name'],p['country'])].add(project)
    academics={};private={};by_project=defaultdict(lambda:{'academic':{},'private':{}})
    def register(store,row):
        id=key(row)
        entity=store.setdefault(id,{'id':id,'organisation_id':row['organisation_id'],'names':set(),'country':row['country'],'activity_types':set(),'ror_candidates':set(),'scheduled':set(),'expanded':set()})
        entity['names'].add(row['name']);entity['activity_types'].add(row['activity_type'])
        if row['ror_id_candidate']:entity['ror_candidates'].add(row['ror_id_candidate'])
        entity['expanded'].update(expanded.get((row['name'],row['country']),set()));return id
    with closing(sqlite3.connect(catalogue.resolve().as_uri()+'?mode=ro',uri=True)) as source:
        source.row_factory=sqlite3.Row
        for row in source.execute("SELECT * FROM participations WHERE activity_type IN ('HES','REC') ORDER BY project_id,name,country"):
            register(academics,row)
        projects={row['project_id']:dict(row) for row in source.execute("SELECT * FROM projects WHERE status='SIGNED' AND start_date<=? AND end_date>=? AND objective!=''",(as_of,as_of))}
        for row in source.execute("SELECT * FROM participations WHERE activity_type IN ('HES','REC','PRC') AND lower(coalesce(ended,''))!='true' ORDER BY project_id,name,country,role"):
            if row['project_id'] not in projects:continue
            kind='private' if row['activity_type']=='PRC' else 'academic';id=register(private if kind=='private' else academics,row)
            bucket=by_project[row['project_id']][kind].setdefault(id,[])
            item={k:row[k] for k in ('name','activity_type','role','ended')}
            if item not in bucket:bucket.append(item)
            if kind=='academic':academics[id]['scheduled'].add(row['project_id'])
        metadata=dict(source.execute('SELECT key,value FROM metadata'))
        ror_records=source.execute('SELECT count(*) FROM institutions').fetchone()[0]
        source_academic_pairs=source.execute("SELECT count(*) FROM (SELECT DISTINCT name,country FROM participations WHERE activity_type IN ('HES','REC'))").fetchone()[0]
    target.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(target)) as db:
        db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE academics(id TEXT PRIMARY KEY,organisation_id TEXT,name TEXT,country TEXT,activity_types_json TEXT,source_names_json TEXT,ror_candidates_json TEXT,scheduled_project_count INTEGER,expanded_project_count INTEGER);
        CREATE TABLE market_candidates(id TEXT PRIMARY KEY,organisation_id TEXT,name TEXT,country TEXT,source_names_json TEXT);
        CREATE TABLE projects(project_id TEXT PRIMARY KEY,title TEXT,acronym TEXT,programme TEXT,start_date TEXT,end_date TEXT,status TEXT,source_updated_at TEXT,source_url TEXT);
        CREATE TABLE links(academic_id TEXT REFERENCES academics(id),market_id TEXT REFERENCES market_candidates(id),project_id TEXT REFERENCES projects(project_id),academic_participations_json TEXT,market_participations_json TEXT,PRIMARY KEY(academic_id,market_id,project_id));
        CREATE INDEX links_market ON links(market_id);CREATE INDEX links_project ON links(project_id);CREATE INDEX academics_country ON academics(country);
        CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
        """)
        for a in academics.values():db.execute('INSERT INTO academics VALUES(?,?,?,?,?,?,?,?,?)',(a['id'],a['organisation_id'],sorted(a['names'])[0],a['country'],json.dumps(sorted(a['activity_types'])),json.dumps(sorted(a['names']),ensure_ascii=False),json.dumps(sorted(a['ror_candidates'])),len(a['scheduled']),len(a['expanded'])))
        linked_private={mid for g in by_project.values() if g['academic'] for mid in g['private'] if any(aid!=mid for aid in g['academic'])}
        for mid in sorted(linked_private):
            m=private[mid];db.execute('INSERT INTO market_candidates VALUES(?,?,?,?,?)',(mid,m['organisation_id'],sorted(m['names'])[0],m['country'],json.dumps(sorted(m['names']),ensure_ascii=False)))
        for pid,g in by_project.items():
            if not g['academic'] or not g['private'] or not any(a!=m for a in g['academic'] for m in g['private']):continue
            p=projects[pid];db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?,?,?,?)',(pid,p['title'],p['acronym'],p['programme'],p['start_date'],p['end_date'],p['status'],p['updated_at'],p['source_url']))
            for aid,ap in g['academic'].items():
                for mid,mp in g['private'].items():
                    if aid==mid:continue
                    db.execute('INSERT INTO links VALUES(?,?,?,?,?)',(aid,mid,pid,json.dumps(ap,ensure_ascii=False),json.dumps(mp,ensure_ascii=False)))
        report={'as_of':as_of,'catalogue_built_at':metadata.get('built_at'),'relationship_type':'cordis_project_co_participation','notice':NOTICE,
            'academic_source_name_country_pairs':source_academic_pairs,'academic_cordis_id_country_or_name_records':len(academics),
            'academic_records_with_scheduled_projects':sum(bool(a['scheduled']) for a in academics.values()),
            'academic_records_with_private_coparticipants':db.execute('SELECT count(DISTINCT academic_id) FROM links').fetchone()[0],
            'private_cordis_id_country_or_name_candidates':len(linked_private),'shared_scheduled_projects':db.execute('SELECT count(*) FROM projects').fetchone()[0],
            'project_level_links':db.execute('SELECT count(*) FROM links').fetchone()[0],
            'distinct_academic_private_pairs':db.execute('SELECT count(*) FROM (SELECT DISTINCT academic_id,market_id FROM links)').fetchone()[0],
            'expanded_academic_name_country_pairs':len(expanded),'expanded_academic_records':sum(bool(a['expanded']) for a in academics.values()),
            'expanded_academic_records_with_private_coparticipants':db.execute('SELECT count(DISTINCT a.id) FROM academics a JOIN links l ON l.academic_id=a.id WHERE a.expanded_project_count>0').fetchone()[0],
            'ror_education_identity_records_separate_inventory':ror_records,'recommendation_ready_profiles':0,
            'identity_notice':'CORDIS IDs are source identifiers, not independently reverified legal entities. Name/country aliases are retained; ROR candidates are unverified. ROR and CORDIS totals overlap and must not be added.',
            'coverage_notice':'All retained HES/REC catalogue institutions enter the directory, including historical-only records with zero active links. PRC candidates and links require dates, SIGNED status and participation not marked ended. Geography follows retained European participation files.'}
        for k,v in {'report':report,'source_catalogue':str(catalogue),'source_corpus':str(corpus),'source_metadata':metadata}.items():db.execute('INSERT INTO metadata VALUES(?,?)',(k,json.dumps(v)))
        db.commit()
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or db.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('Market discovery database integrity failed.')
    return report


def find(db_path,name,limit=10):
    if not 1<=limit<=20:raise ValueError('Use limit 1-20.')
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        rows=db.execute('SELECT a.id,a.name,a.country,a.activity_types_json,a.scheduled_project_count,a.expanded_project_count,COUNT(DISTINCT l.market_id) private_candidates FROM academics a LEFT JOIN links l ON l.academic_id=a.id WHERE a.source_names_json LIKE ? GROUP BY a.id ORDER BY a.scheduled_project_count DESC,a.name LIMIT ?',('%'+name+'%',limit)).fetchall()
    return {'notice':NOTICE,'academics':[dict(x) for x in rows]}


def partners(db_path,academic_id,limit=10):
    if not 1<=limit<=20:raise ValueError('Use limit 1-20.')
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row;rows=db.execute('SELECT m.id,m.name,m.country,COUNT(DISTINCT l.project_id) shared_projects FROM links l JOIN market_candidates m ON m.id=l.market_id WHERE l.academic_id=? GROUP BY m.id ORDER BY shared_projects DESC,m.name LIMIT ?',(academic_id,limit)).fetchall();out=[]
        for row in rows:
            item=dict(row);item['project_examples']=[dict(p) for p in db.execute('SELECT p.project_id,p.title,p.source_url,p.start_date,p.end_date,p.source_updated_at,l.academic_participations_json,l.market_participations_json FROM links l JOIN projects p ON p.project_id=l.project_id WHERE l.academic_id=? AND l.market_id=? ORDER BY p.project_id LIMIT 3',(academic_id,row['id']))];out.append(item)
    return {'academic_id':academic_id,'ranking':'Shared-project count only, not topic/market fit. Entity/contact/mandate review pending.','notice':NOTICE,'candidates':out}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('build','find','partners'));p.add_argument('--catalogue',type=Path,default=ROOT/'runtime/researchbridge.db');p.add_argument('--corpus',type=Path,default=ROOT/'runtime/expanded/full_abstract.db');p.add_argument('--db',type=Path,default=ROOT/'runtime/market_catalogue.db');p.add_argument('--as-of',default='2026-11-18');p.add_argument('--name');p.add_argument('--academic-id');p.add_argument('--limit',type=int,default=10);p.add_argument('--report',type=Path);a=p.parse_args()
    result=build(a.catalogue,a.corpus,a.db,a.as_of) if a.action=='build' else find(a.db,a.name or '',a.limit) if a.action=='find' else partners(a.db,a.academic_id or '',a.limit)
    if a.report:a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
