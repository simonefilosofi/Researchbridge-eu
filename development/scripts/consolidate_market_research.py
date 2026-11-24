"""Combine source-listed and newly discovered website leads without approving contacts."""
import argparse,gzip,hashlib,json,sqlite3
from collections import Counter,defaultdict
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def rows(path,sql):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute(sql)]

def write_gzip(path,records):
    path.parent.mkdir(parents=True,exist_ok=True)
    with gzip.GzipFile(filename=str(path),mode='wb',mtime=0) as f:
        for record in records:f.write((json.dumps(record,ensure_ascii=False)+'\n').encode())

def consolidate(market,source_web,discovered_web,discovery,review_registry,jobs,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    profiles=json.loads(Path(review_registry).read_text());reviewed={p['market_id']:p for p in profiles['profiles']}
    searches=defaultdict(list)
    for p in sorted(Path(discovery).glob('search_*.json')):
        for record in json.loads(p.read_text()):searches[record['market_id']].append(record)
    known={r['id']:r for r in rows(market,'SELECT * FROM market_candidates')}
    if set(searches)-known.keys():raise ValueError('Unknown market ID in search record.')
    obs=defaultdict(dict)
    for path in [source_web,discovered_web]:
        for row in rows(path,'SELECT observation_json FROM observations'):
            item=json.loads(row['observation_json'])
            if item['market_id'] not in known:raise ValueError('Unknown observation market ID.')
            obs[item['market_id']][item['url']]=item
    job_ids={mid for item in json.loads(Path(jobs).read_text()) for mid in item['market_ids']}
    project_counts={r['market_id']:r['n'] for r in rows(market,'SELECT market_id,count(DISTINCT project_id) n FROM links GROUP BY market_id')}
    queue=[];ledger=[];states=Counter();desc=set();email=set();both=set();unique=set();searched=set();service_failures=set();no_specific_lead=0
    for mid,candidate in sorted(known.items()):
        attempts=searches[mid];valid=[a for a in attempts if a['status'] not in ('search_service_error','search_tool_error')]
        if any(a['status'] in ('search_service_error','search_tool_error') for a in attempts):service_failures.add(mid)
        if valid:searched.add(mid)
        if mid not in reviewed and not valid:raise ValueError('Candidate still needs a successful named-search attempt: '+mid)
        sources={};queries=[]
        for record in valid:
            queries.append({'query':record['query'],'attempted_at':record['attempted_at'],'status':record['status']})
            for result in record['results']:sources[result['url']]={'title':result['title'],'url':result['url']}
        if valid and not sources:no_specific_lead+=1
        ledger.append({'market_id':mid,'name':candidate['name'],'country':candidate['country'],'searches':queries,'search_source_leads':list(sources.values()),'existing_profile_review':mid in reviewed,'service_failures_retried':len(attempts)-len(valid),'identity_match':'not_implied_by_search_result'})
        pages=list(obs[mid].values());profile=reviewed.get(mid)
        descriptions=[{'text':o['description'],'source_url':o['url'],'kind':o['description_kind'],'review_status':'unreviewed_website_lead'} for o in pages if o['description']]
        contacts={}
        for o in pages:
            for item in o['emails']:
                key=item['email'];contact=contacts.setdefault(key,{'email':key,'status':'unreviewed_public_page_lead','sources':[],'deliverability':'not_tested'})
                contact['sources'].append({'url':o['url'],'observed_at':o['observed_at'],'context':item['context']})
        if profile:
            descriptions.insert(0,{'text':profile['description'],'source_id':profile['description_source_id'],'kind':'inspected_profile_description','review_status':'inspected_with_explicit_gaps'})
            for item in profile['contacts']:
                if item['kind']!='email':continue
                value=contacts.setdefault(item['value'],{'email':item['value'],'sources':[],'deliverability':'not_tested'})
                value['status']='role_labelled_source_inspected_requires_user_review';value['purpose']=item['purpose'];value['source_id']=item['source_id']
        if descriptions:desc.add(mid)
        if contacts:email.add(mid)
        if descriptions and contacts:both.add(mid)
        unique.update(contacts)
        state='inspected_profile_with_gaps' if profile else ('website_evidence_identity_and_role_review_pending' if pages else ('site_lead_fetch_unresolved' if mid in job_ids else 'named_search_no_checked_company_site'))
        states[state]+=1
        queue.append({'market_id':mid,'name':candidate['name'],'country':candidate['country'],'research_status':state,'named_search_attempted':bool(valid),'existing_official_profile_review':bool(profile),'candidate_source_urls':list(sources),'current_project_count':project_counts[mid],'current_link_as_of':'2026-11-18','current_project_portal_form_available_in_source':True,'portal_delivery_tested':False,'description_leads':descriptions,'public_email_leads':list(contacts.values()),'recipient_approved':False,'missing_description':not bool(descriptions),'missing_public_email':not bool(contacts),'absence_notice':'Missing means not established in checked sources; not proof that no website or public email exists.'})
    write_gzip(output/'enrichment_queue_v2.jsonl.gz',queue);write_gzip(output/'named_search_leads.jsonl.gz',ledger)
    report={'as_of':'2026-11-18','candidate_records':len(known),'remaining_records_named_search_attempted':len(searched),'existing_inspected_profiles':len(reviewed),'records_neither_searched_nor_previously_reviewed':len(set(known)-searched-set(reviewed)),
        'records_with_temporary_search_errors_later_retried':len(service_failures&searched),'records_with_named_search_but_no_candidate_specific_result':no_specific_lead,
        'candidates_with_description_leads':len(desc),'candidates_with_public_email_leads':len(email),'candidates_with_both_description_and_email_leads':len(both),'distinct_public_email_strings':len(unique),
        'records_without_description_leads':len(known)-len(desc),'records_without_public_email_leads':len(known)-len(email),'research_states':dict(states),
        'individually_inspected_profiles':len(reviewed),'inspected_email_routes':sum(c['kind']=='email' for p in reviewed.values() for c in p['contacts']),'inspected_official_form_routes':sum(c['kind']=='official_form' for p in reviewed.values() for c in p['contacts']),
        'automatic_recommendation_ready_profiles_added':0,'new_dense_embeddings':0,'new_openai_api_requests':0,'messages_sent':0,
        'notice':'All remaining names received a web-search attempt, not a guaranteed official-entity match. Combined counts include unreviewed website leads. Public email, deliverability, legal identity, mandate and relevance cannot be guaranteed for every candidate. No missing address was guessed.'}
    (output/'coverage_v2.json').write_text(json.dumps(report,indent=2)+'\n');return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--market',type=Path,default=ROOT/'runtime/market_profiles.db');p.add_argument('--source-web',type=Path,required=True);p.add_argument('--discovered-web',type=Path,required=True);p.add_argument('--discovery',type=Path,required=True);p.add_argument('--reviews',type=Path,default=ROOT/'data/market/reviewed_entity_profiles.json');p.add_argument('--jobs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(consolidate(a.market,a.source_web,a.discovered_web,a.discovery,a.reviews,a.jobs,a.output),indent=2))
if __name__=='__main__':main()
