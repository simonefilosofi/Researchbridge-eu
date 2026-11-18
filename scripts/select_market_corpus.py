"""Select inspected entity descriptions; keep contact readiness independent of retrieval."""
import argparse,gzip,hashlib,json,re,sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent.parent


def digest(text):return hashlib.sha256(text.encode()).hexdigest()

def read_queue(path):
    with gzip.open(path,'rt') as f:return [json.loads(line) for line in f]


def unique(records,key):
    result={item[key]:item for item in records}
    if len(result)!=len(records):raise ValueError('Duplicate '+key)
    return result


def public_page(url):
    parsed=urlsplit(url or '')
    return parsed.scheme in ('http','https') and bool(parsed.hostname) and not parsed.username


def useful_description(text):
    return isinstance(text,str) and len(text.strip())>=40 and len(text.split())>=6 and not re.search(r'add a brief description|just another wordpress|domain.{0,25}(sale|expired)|access denied|enable javascript',text,re.I)


def source_check(sid,sources,review,archive_root):
    if sid not in sources:raise ValueError('Unknown inspected source '+sid)
    source=sources[sid]
    if source['source_kind']!='official_organisation_page' or not source.get('review','').startswith('assistant_inspected') or not source.get('observed_at') or not public_page(source['url']):raise ValueError('Source lacks inspected official-page provenance '+sid)
    expected=review['source_sha256'].get(sid)
    if expected!=source['sha256']:raise ValueError('Source changed after review '+sid)
    if hashlib.sha256((Path(archive_root)/source['archive_path']).read_bytes()).hexdigest()!=expected:raise ValueError('Archive hash mismatch '+sid)
    return source


def eligible_record(row,profile,review,sources,archive_root):
    text=profile.get('description')
    if not useful_description(text):raise ValueError('Approved description is not meaningful '+row['market_id'])
    if digest(text)!=review['description_sha256'] or profile['description_source_id']!=review['description_source_id']:raise ValueError('Description changed after review '+row['market_id'])
    if not profile.get('identity_note') or not profile.get('identity_source_ids') or set(profile['identity_source_ids'])!=set(review['identity_source_ids']):raise ValueError('Missing or changed identity evidence')
    used=set(profile['identity_source_ids']+[profile['description_source_id']])
    for sid in used:source_check(sid,sources,review,archive_root)
    contacts=[]
    for contact in profile.get('contacts',[]):
        if contact['kind'] not in ('email','official_form','official_page'):continue
        source=source_check(contact['source_id'],sources,review,archive_root);used.add(contact['source_id'])
        if not contact.get('purpose') or not contact.get('scope'):raise ValueError('Unreviewed contact purpose')
        if contact['kind']=='email' and contact['value'] not in source['excerpt']:raise ValueError('Email missing from inspected evidence')
        if contact['kind']!='email' and (not public_page(contact['value']) or contact['value']!=source['url']):raise ValueError('Unsupported official contact route')
        contacts.append({**contact,'recipient_approved':False,'requires_user_review':True,'deliverability':'not_tested'})
    state='email_available_requires_review' if any(c['kind']=='email' for c in contacts) else ('official_page_or_form_available' if contacts else 'contact_research_needed')
    return {'market_id':row['market_id'],'display_name':profile['display_name'],'country':row['country'],'entity_type':profile['entity_type'],'description':text,
        'description_source_id':profile['description_source_id'],'description_source_url':sources[profile['description_source_id']]['url'],
        'matching_eligible':True,'identity_scope':'Official source identity checked for research discovery; independent registry verification and engagement checks remain open.',
        'identity_note':profile['identity_note'],'review_gaps':profile.get('review_gaps',[]),'current_project_count':row['current_project_count'],'current_link_as_of':row['current_link_as_of'],
        'contact_state':state,'contacts':contacts,'current_project_portal_form_available_in_source':row['current_project_portal_form_available_in_source'],
        'portal_scope':'Project intermediary fallback; not a company email, approved recipient or tested delivery route.','recipient_approved':False,'send_ready':False,
        'source_ids':sorted(used),'embedding_text':profile['display_name']+'\n'+profile['entity_type']+'\n'+text}


def build(queue_path,profiles_path,reviews_path,target,output,archive_root=ROOT):
    target=Path(target);output=Path(output)
    if target.exists():raise ValueError('Use a new selection database; original datasets are never overwritten.')
    queue=read_queue(queue_path);candidates=unique(queue,'market_id')
    registry=json.loads(Path(profiles_path).read_text());profiles=unique(registry['profiles'],'market_id');sources=unique(registry['sources'],'id')
    reviews=unique(json.loads(Path(reviews_path).read_text())['reviews'],'market_id')
    if set(reviews)-candidates.keys() or set(reviews)-profiles.keys():raise ValueError('Review references an unknown entity')
    pool=Counter();states=Counter();contact_states=Counter();eligible=[];pending=[];selected=[]
    for row in queue:
        mid=row['market_id'];has_desc=any(d.get('text','').strip() for d in row['description_leads']);has_email=bool(row['public_email_leads'])
        category=('description_and_email' if has_email else 'description_only') if has_desc else ('email_only' if has_email else 'neither');pool[category]+=1
        review=reviews.get(mid);record=None
        if review and review['decision'] not in ('allow_description_for_discovery','identity_pending','description_pending','reject'):raise ValueError('Unknown review decision')
        if has_desc and review and review['decision']=='allow_description_for_discovery':
            record=eligible_record(row,profiles[mid],review,sources,archive_root);eligible.append(record);state='eligible_description';contact_states[record['contact_state']]+=1
        elif has_desc:
            state='identity_pending' if review and review['decision']=='identity_pending' else ('rejected_description' if review and review['decision']=='reject' else 'description_and_identity_review_pending')
        else:state='excluded_no_description'
        states[state]+=1
        status={'market_id':mid,'name':row['name'],'country':row['country'],'pool_category':category,'matching_eligible':record is not None,'selection_state':state,
            'contact_state':record['contact_state'] if record else 'not_assessed_for_outreach','public_email_lead_count':len(row['public_email_leads']),'description_lead_count':len(row['description_leads']),
            'source_queue':'data/market/enrichment_queue_v2.jsonl.gz','current_project_count':row['current_project_count'],'current_link_as_of':row['current_link_as_of'],'recipient_approved':False,'send_ready':False}
        selected.append(status)
        if has_desc:pending.append(status)
    target.parent.mkdir(parents=True,exist_ok=True);output.mkdir(parents=True,exist_ok=True)
    used={sid for record in eligible for sid in record['source_ids']}
    with closing(sqlite3.connect(target)) as db:
        db.executescript('CREATE TABLE selection(market_id TEXT PRIMARY KEY,matching_eligible INTEGER,status_json TEXT); CREATE TABLE entities(market_id TEXT PRIMARY KEY,record_json TEXT); CREATE TABLE sources(source_id TEXT PRIMARY KEY,record_json TEXT); CREATE VIRTUAL TABLE passages USING fts5(market_id UNINDEXED,text); CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);')
        db.executemany('INSERT INTO selection VALUES(?,?,?)',[(r['market_id'],r['matching_eligible'],json.dumps(r,ensure_ascii=False)) for r in selected])
        for record in eligible:
            db.execute('INSERT INTO entities VALUES(?,?)',(record['market_id'],json.dumps(record,ensure_ascii=False)));db.execute('INSERT INTO passages VALUES(?,?)',(record['market_id'],record['embedding_text']))
        for sid in sorted(used):db.execute('INSERT INTO sources VALUES(?,?)',(sid,json.dumps(sources[sid],ensure_ascii=False)))
        report={'candidate_records':len(queue),'pool_categories':dict(pool),'retained_description_review_pool':len(pending),'matching_eligible_descriptions':len(eligible),'selection_states':dict(states),'eligible_contact_states':dict(contact_states),
            'unreviewed_email_leads_promoted':0,'recipient_approvals_created':0,'dense_embeddings_created':0,'production_agent_integration':False,
            'policy':'Keep sourced descriptions with or without email. Only explicit description/identity review admits entity text to matching. Email-only records stay in enrichment. Contacts are metadata and require user review; no sending.'}
        db.execute('INSERT INTO metadata VALUES(?,?)',('selection_report',json.dumps(report)));db.commit()
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Selection database integrity failed')
    (output/'matching_corpus.json').write_text(json.dumps({'version':1,'scope':'Inspected descriptions for research discovery; conditional entity suitability still needs evidence.','entities':eligible,'sources':[sources[sid] for sid in sorted(used)]},indent=2,ensure_ascii=False)+'\n')
    with gzip.GzipFile(filename=str(output/'description_review_pool.jsonl.gz'),mode='wb',mtime=0) as f:
        for item in pending:f.write((json.dumps(item,ensure_ascii=False)+'\n').encode())
    (output/'selection_report.json').write_text(json.dumps(report,indent=2)+'\n');return report


def read_entity(db_path,market_id):
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        row=db.execute('SELECT record_json FROM entities WHERE market_id=?',(market_id,)).fetchone()
    if row is None:raise ValueError('Entity has no description approved for matching')
    return json.loads(row[0])


def search(db_path,query,limit=5):
    if not 1<=limit<=20:raise ValueError('Use limit 1-20')
    terms=re.findall(r'[^\W_]+',query,flags=re.UNICODE)[:16]
    if not terms:return []
    expression=' OR '.join('"'+t+'"' for t in terms)
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        rows=db.execute('SELECT e.record_json,bm25(passages) FROM passages JOIN entities e USING(market_id) WHERE passages MATCH ? ORDER BY bm25(passages),market_id LIMIT ?',(expression,limit)).fetchall()
    return [{'entity':json.loads(raw),'bm25_score':score} for raw,score in rows]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['build','search','read']);p.add_argument('--queue',type=Path,default=ROOT/'data/market/enrichment_queue_v2.jsonl.gz');p.add_argument('--profiles',type=Path,default=ROOT/'data/market/reviewed_entity_profiles.json');p.add_argument('--reviews',type=Path,default=ROOT/'data/market/corpus_review_decisions.json');p.add_argument('--db',type=Path,default=ROOT/'runtime/market_corpus.db');p.add_argument('--output',type=Path,default=ROOT/'runtime/market_selection');p.add_argument('--query',default='');p.add_argument('--market-id');a=p.parse_args()
    result=build(a.queue,a.profiles,a.reviews,a.db,a.output) if a.action=='build' else search(a.db,a.query) if a.action=='search' else read_entity(a.db,a.market_id)
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
