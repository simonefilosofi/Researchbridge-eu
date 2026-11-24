"""Plan bounded official-site collection and retain unreviewed evidence separately.

Network downloads are performed separately with curl. No emails are sent, guessed,
verified for delivery, or promoted to approved recipients by this module.
"""
import argparse
import datetime as dt
import hashlib
import ipaddress
import json
import re
import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

ROOT=Path(__file__).resolve().parent.parent
EMAIL=re.compile(r'(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])',re.I)
EXCLUDED=re.compile(r'privacy|datenschutz|dataprotection|dpo|gdpr|rodo|whistle|compliance|communication|isb@|recruit|career|jobs|press|media|stampa|comunicazione|seleccion|risorseumane|lopd|legalmail|pec[.@]|webmaster|abuse|noreply|no-reply|example\.|sentry|wixpress',re.I)
ROUTE=re.compile(r'contact|kontakt|contatti|contacto|about|chi-siamo|ueber|company',re.I)


def public_url(url):
    try:
        p=urlsplit(url);host=(p.hostname or '').lower()
        if p.scheme not in ('https','http') or not host or p.username or p.password or p.port not in (None,80,443):return None
        if host=='localhost' or '.' not in host or host.endswith(('.local','.internal','.localhost','.test','.example','.invalid')):return None
        try:ipaddress.ip_address(host);return None
        except ValueError:pass
        if not re.fullmatch(r'[a-z0-9.-]+',host):return None
        return urlunsplit((p.scheme,p.netloc,p.path or '/',p.query,''))
    except ValueError:return None


def host_key(url):return (urlsplit(url).hostname or '').lower().removeprefix('www.')


def same_site(url,source):
    return bool(public_url(url) and host_key(url)==host_key(source))


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.parts=[];self.links=[];self.description=None;self.title=[];self.skip=0;self.in_title=False;self.paragraphs=[];self.paragraph=None;self.published_encoded_emails=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('data-cfemail'):
            try:
                data=bytes.fromhex(a['data-cfemail']);decoded=bytes(b^data[0] for b in data[1:]).decode('utf-8')
                if EMAIL.fullmatch(decoded):self.published_encoded_emails.append(decoded)
            except (ValueError,UnicodeDecodeError,IndexError):pass
        if tag in ('script','style','noscript'):self.skip+=1
        if tag=='title':self.in_title=True
        if tag=='p':self.paragraph=[]
        if tag=='a' and a.get('href'):self.links.append(a['href'])
        if tag=='meta' and (a.get('name','').lower()=='description' or a.get('property','').lower()=='og:description') and a.get('content'):
            if not self.description:self.description=' '.join(a['content'].split())[:1800]
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript'):self.skip=max(0,self.skip-1)
        if tag=='title':self.in_title=False
        if tag=='p' and self.paragraph is not None:
            self.paragraphs.append(' '.join(' '.join(self.paragraph).split()));self.paragraph=None
    def handle_data(self,text):
        if not self.skip:
            self.parts.append(text)
            if self.paragraph is not None:self.paragraph.append(text)
            if self.in_title:self.title.append(text)
    @property
    def text(self):return ' '.join(' '.join(self.parts).split())


def job(url,kind,market_ids,parent=None):
    jid=hashlib.sha256(url.encode()).hexdigest()[:24]
    return {'id':jid,'url':url,'kind':kind,'market_ids':sorted(set(market_ids)),'parent_id':parent}


def initial_jobs(database):
    groups={}
    with closing(sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        for mid,url in c.execute('SELECT DISTINCT market_id,website FROM source_observations WHERE website IS NOT NULL ORDER BY market_id,website'):
            url=public_url(url)
            if not url:continue
            # Try HTTPS for source-listed HTTP sites; retain source URL separately in jobs.
            source=url
            if url.startswith('http://'):url='https://'+url[7:]
            bucket=groups.setdefault(url,{'ids':[],'sources':set()});bucket['ids'].append(mid);bucket['sources'].add(source)
    out=[]
    for url,data in sorted(groups.items()):
        item=job(url,'source_listed_site',data['ids']);item['source_urls']=sorted(data['sources']);out.append(item)
    return out


def load_page(root,item):
    raw=Path(root)/'raw';p=raw/(item['id']+'.html');meta=raw/(item['id']+'.json')
    if not meta.exists():return None,None
    try:m=json.loads(meta.read_text())
    except (ValueError,OSError):return None,None
    if not p.exists():return m,None
    if m.get('http_code')!=200 or m.get('exitcode',0)!=0 or 'html' not in (m.get('content_type') or '').lower():return m,None
    if not same_site(m.get('url_effective',item['url']),item['url']):return m,None
    page=Page();page.feed(p.read_text(errors='replace'));return m,page


def follow_jobs(root,jobs):
    out={};seen={x['url'] for x in jobs}
    for item in jobs:
        m,page=load_page(root,item)
        if m and not page and m.get('http_code') in (301,302,303,307,308):
            url=urljoin(item['url'],m.get('redirect_url') or '')
            if same_site(url,item['url']) and url not in seen:
                entry=out.setdefault(url,job(url,'same_site_redirect',item['market_ids'],item['id']));entry['market_ids']=sorted(set(entry['market_ids']+item['market_ids']))
        if not page or item['kind']=='same_site_contact_or_about':continue
        links=[]
        for href in page.links:
            url=urljoin(item['url'],href)
            if same_site(url,item['url']) and ROUTE.search(urlsplit(url).path) and url not in seen and not urlsplit(url).query and not re.search(r'\.(pdf|zip|png|jpg)$',url,re.I):links.append(url)
        links=sorted(set(links),key=lambda u:('contact' not in u.lower() and 'kontakt' not in u.lower(),len(u)))[:2]
        for url in links:
            entry=out.setdefault(url,job(url,'same_site_contact_or_about',item['market_ids'],item['id']));entry['market_ids']=sorted(set(entry['market_ids']+item['market_ids']))
    return list(out.values())


def extract(page,url=''):
    text=page.text;emails=[];excluded=[]
    explicit=re.sub(r'\s*(?:\[at\]|\(at\))\s*','@',text,flags=re.I)
    explicit=re.sub(r'\s*(?:\[dot\]|\(dot\))\s*','.',explicit,flags=re.I)
    wrong_page=bool(re.search(r'press|newsroom|media.contact|career|vacanc|jobs|privacy|datenschutz',url+' '+' '.join(page.title),re.I))
    for address in sorted(set(EMAIL.findall(text))|set(EMAIL.findall(explicit))|set(page.published_encoded_emails)|{m for href in page.links if href.lower().startswith('mailto:') for m in EMAIL.findall(href)}):
        if EXCLUDED.search(address) or address.lower().endswith(('.png','.jpg','.jpeg','.gif','.svg','.webp')) or wrong_page:
            excluded.append({'email':address,'reason':'unsuitable_address_or_page_purpose'});continue
        pos=text.lower().find(address.lower());context=text[max(0,pos-180):pos+len(address)+180] if pos>=0 else ('Public page-encoded email; role context not established.' if address in page.published_encoded_emails else 'Published mailto or explicitly obfuscated address; role context not established.')
        if re.search(r'data protection officer|protection des donn|recruitment|press enquiries|press contact|media enquiries|head of communications|communications manager|schwachstellen|inspektor danych',context,re.I):
            excluded.append({'email':address,'reason':'unsuitable_visible_context'});continue
        emails.append({'email':address,'context':context,'status':'public_source_extracted_role_and_entity_review_pending','deliverability':'not_tested'})
    title=' '.join(page.title).strip()
    description=page.description
    bad_description=lambda value:not value or len(value)<45 or bool(re.search(r'add a brief description|just another wordpress|domain.{0,25}(sale|expired)|buy this domain|cookie policy|privacy policy|access denied|enable javascript',value,re.I))
    kind='website_meta_description_self_report'
    if bad_description(description):
        description=next((x[:1800] for x in page.paragraphs if 100<=len(x)<=1800 and not re.search(r'cookie|privacy|subscribe|newsletter|javascript|copyright|all rights reserved|consent',x,re.I)),None)
        kind='website_visible_paragraph_unreviewed' if description else None
    if wrong_page or re.search(r'contact|kontakt|contatti|contacto|επικοινων',title,re.I):description=None;kind=None
    return {'title':title,'description':description,'description_kind':kind,'emails':emails,'excluded_emails':excluded}



def compile_evidence(database,root,jobs,target,archive_subdir="bulk"):
    if archive_subdir not in ("bulk","discovered"):raise ValueError("Unknown archive subdirectory.")
    target=Path(target)
    if target.exists():raise ValueError('Use a new evidence database.')
    counts=defaultdict(int);with_descriptions=set();with_emails=set();visited=set();observations=[]
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    for item in jobs:
        m,page=load_page(root,item)
        if not m:counts['no_complete_response']+=1;continue
        counts['http_'+str(m.get('http_code'))]+=1
        if not page:continue
        counts['html_pages']+=1;data=extract(page,item['url']);raw=Path(root)/'raw'/(item['id']+'.html')
        observed=dt.datetime.fromtimestamp(raw.stat().st_mtime,dt.timezone.utc).isoformat()
        for mid in item['market_ids']:
            visited.add(mid)
            if data['description']:with_descriptions.add(mid)
            if data['emails']:with_emails.add(mid)
            observations.append({'market_id':mid,'url':item['url'],'job_id':item['id'],'observed_at':observed,'sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'archive_path':'runtime/market_research/'+archive_subdir+'/raw/'+raw.name,'source_kind':('named_search_website_identity_pending' if archive_subdir=='discovered' else 'source_listed_organisation_site_entity_match_pending'),'identity_status':'source_url_association_not_independent_legal_entity_match',**data})
    target.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(target)) as c:
        c.executescript('CREATE TABLE observations(market_id TEXT,url TEXT,observation_json TEXT,PRIMARY KEY(market_id,url)); CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT); CREATE INDEX observations_market ON observations(market_id);')
        for o in observations:c.execute('INSERT OR REPLACE INTO observations VALUES(?,?,?)',(o['market_id'],o['url'],json.dumps(o,ensure_ascii=False)))
        with closing(sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True)) as source:total=source.execute('SELECT count(*) FROM market_candidates').fetchone()[0]
        report={'compiled_at':now,'candidate_pool':total,'jobs_planned':len(jobs),'response_counts':dict(counts),'candidates_with_html_pages':len(visited),'candidates_with_extracted_description':len(with_descriptions),'candidates_with_extracted_public_email':len(with_emails),'candidates_without_extracted_description':total-len(with_descriptions),'candidates_without_extracted_public_email':total-len(with_emails),'automatic_observations':len(observations),'recommendation_ready_profiles_added':0,'policy':'Website text and public emails are unreviewed observations, not approved recipients, legal identity verification, portfolio proof or investment mandates. No guessed email, model calls, embeddings or sending.'}
        c.execute('INSERT INTO metadata VALUES(?,?)',('report',json.dumps(report)));c.commit()
    return report


def fetch_jobs(root,jobs,workers=8):
    """Resumable bounded download; redirects are planned/checked by follow_jobs."""
    if not 1<=workers<=24:raise ValueError('Use 1-24 workers.')
    raw=Path(root)/'raw';raw.mkdir(parents=True,exist_ok=True)
    def fetch(item):
        if not public_url(item['url']):return 'rejected'
        meta=raw/(item['id']+'.json');body=raw/(item['id']+'.html')
        if meta.exists():return 'already_attempted'
        args=['curl','-fsSL','--max-redirs','0','--connect-timeout','4','--max-time','9','--max-filesize','1500000','--proto','=https,http','--proto-redir','=https,http','--user-agent','ResearchBridgeEU course research','--output',str(body),'--write-out','%{json}',item['url']]
        result=subprocess.run(args,capture_output=True,text=True,timeout=15)
        try:json.loads(result.stdout)
        except ValueError:return 'no_metadata'
        meta.write_text(result.stdout)
        return 'success' if result.returncode==0 else 'failed_or_redirect'
    counts=defaultdict(int)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for status in pool.map(fetch,jobs):counts[status]+=1
    return dict(counts)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['plan','fetch','follow','compile']);p.add_argument('--database',type=Path,default=ROOT/'runtime/market_profiles.db');p.add_argument('--root',type=Path,default=ROOT/'runtime/market_research/bulk');p.add_argument('--jobs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path);p.add_argument('--archive-subdir',choices=['bulk','discovered'],default='bulk');a=p.parse_args()
    if a.action=='plan':result=initial_jobs(a.database)
    elif a.action=='fetch':
        print(json.dumps(fetch_jobs(a.root,json.loads(a.jobs.read_text()))));return
    elif a.action=='follow':result=follow_jobs(a.root,json.loads(a.jobs.read_text()))
    else:result=compile_evidence(a.database,a.root,json.loads(a.jobs.read_text()),a.output,a.archive_subdir)
    if a.action!='compile':a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'jobs':len(result)}))
    else:
        if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2))
if __name__=='__main__':main()
