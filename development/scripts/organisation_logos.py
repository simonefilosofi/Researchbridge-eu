"""Catalogue-wide logo research. Source identity and image type remain explicit."""
import argparse,collections,gzip,hashlib,ipaddress,json,re,sqlite3,unicodedata
from contextlib import closing
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urlunsplit,quote
from xml.etree import ElementTree
ROOT=Path(__file__).resolve().parent.parent

def read_db(path,sql):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.row_factory=sqlite3.Row;return [dict(r) for r in c.execute(sql)]
def normal(text):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKD',text).casefold(),re.UNICODE))
def url(value):
    try:
        p=urlsplit(value or '');h=p.hostname or ''
        if p.scheme not in ('http','https') or not h or p.username or p.password or p.port not in (None,80,443):return None
        if '.' not in h or h.endswith(('.local','.internal','.localhost','.invalid')):return None
        try:ipaddress.ip_address(h);return None
        except ValueError:pass
        return urlunsplit((p.scheme,p.netloc,quote(p.path or '/',safe="/%:@!$&'()*+,;=-._~"),quote(p.query,safe="=&/?:@!$'()*+,;~-._%"),''))
    except ValueError:return None
def host(value):return (urlsplit(value).hostname or '').lower().removeprefix('www.')
def jid(value):return hashlib.sha256(value.encode()).hexdigest()[:24]
def write(path,data):Path(path).parent.mkdir(parents=True,exist_ok=True);Path(path).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def rows(path):
    with gzip.open(path,'rt') as f:
        for line in f:yield json.loads(line)

def prepare(repo,root):
    repo,root=Path(repo),Path(root);entities={};ror_index=collections.defaultdict(set);ror_data={}
    for table,kind in [('academics','academic'),('market_candidates','market')]:
        for r in read_db(repo/'runtime/market_catalogue.db','SELECT * FROM '+table):
            e=entities.setdefault(r['id'],{'id':r['id'],'name':r['name'],'country':r['country'],'roles':[],'names':[],'websites':[]})
            e['roles'].append(kind);e['names']=sorted(set(e['names']+json.loads(r['source_names_json'])))
    for r in read_db(repo/'runtime/researchbridge.db','SELECT * FROM institutions'):
        p=json.loads(r['payload']);countries={l['country_code'] for l in p['locations']};country=sorted(countries)[0] if countries else ''
        names=sorted({p['name']}|{n['value'] for n in p['names'] if 'acronym' not in n['types']});key='ror:'+p['ror_id'].rsplit('/',1)[-1]
        entities[key]={'id':key,'name':p['name'],'country':country,'roles':['ror_education'],'names':names,'websites':[]};ror_data[key]=p
        for n in names:ror_index[(normal(n),country)].add(key)
    def add(e,website,origin,priority):
        website=url(website)
        if website:e['websites'].append({'url':website,'association':origin,'priority':priority})
    # Broader ROR source also supplies exact aliases for research institutes.
    allror={p['ror_id']:p for p in rows(repo/'data/processed/europe_research_organisations.jsonl.gz')}
    fullindex=collections.defaultdict(set)
    for rk,rp in allror.items():
        for loc in rp.get('locations',[]):
            for n in rp.get('names',[]):
                if 'acronym' not in n['types']:fullindex[(normal(n['value']),loc['country_code'])].add(rk)
    for e in entities.values():
        if 'academic' in e['roles'] and not e['websites']:
            candidates=set().union(*(fullindex.get((normal(n),e['country']),set()) for n in e['names']))
            if len(candidates)==1:add(e,allror[next(iter(candidates))].get('website'),'unique_exact_name_country_ror_candidate',80)
    for key,p in ror_data.items():add(entities[key],p.get('website'),'ror_source_website',100)
    # Exact name/country is a registry candidate; do not merge ROR and CORDIS IDs.
    for e in list(entities.values()):
        if 'academic' in e['roles']:
            candidates=set().union(*(ror_index.get((normal(n),e['country']),set()) for n in e['names']))
            if len(candidates)==1:
                rk=next(iter(candidates));add(e,ror_data[rk].get('website'),'unique_exact_name_country_ror_candidate',80)
    for p in (repo/'data/processed').glob('*_europe_participations.jsonl.gz'):
        for r in rows(p):
            key='cordis:'+str(r['organisation_id'])+':'+r['country']
            if key in entities:add(entities[key],r.get('website'),'cordis_source_website',70 if 'horizon_europe' in p.name else 50)
    cache={};page_candidates=collections.defaultdict(list)
    for path in ['runtime/market_source_web_evidence_v2.db','runtime/market_discovered_evidence.db']:
        for r in read_db(repo/path,'SELECT observation_json FROM observations'):
            o=json.loads(r['observation_json']);u=url(o['url'])
            if not u:continue
            cache[u]=o['archive_path'];page_candidates[host(u)].append((len(urlsplit(u).path),u,o['archive_path']))
            if o['market_id'] in entities:add(entities[o['market_id']],u,'named_site_identity_pending' if 'discovered' in path else 'cordis_site_observation',30 if 'discovered' in path else 75)
    registry=json.loads((repo/'data/academic_contact_entities.json').read_text())['entities'];sources=json.loads((repo/'data/academic_contact_sources.json').read_text())['sources']
    for a in registry:
        matches=[e for e in entities.values() if e['country']==a['country'] and set(e['names']).intersection(a['source_names'])]
        for e in matches:
            for s in sources:
                if s['entity_id']==a['entity_id']:add(e,s['url'],'inspected_academic_source',110)
    profiles=json.loads((repo/'data/market/reviewed_entity_profiles.json').read_text())['profiles']
    for p in profiles:
        if p['market_id'] in entities:
            corpus_sources={s['id']:s for s in json.loads((repo/'data/market/reviewed_entity_profiles.json').read_text())['sources']};add(entities[p['market_id']],corpus_sources[p['description_source_id']]['url'],'inspected_market_source',110)
    sites={}
    for e in entities.values():
        unique={}
        for w in sorted(e['websites'],key=lambda w:-w['priority']):unique.setdefault(host(w['url']),w)
        e['websites']=list(unique.values())[:2]
        for w in e['websites']:
            h=host(w['url']);site=sites.setdefault(h,{'id':jid(h),'host':h,'url':w['url'],'entity_ids':[],'cached_pages':[],'associations':[]})
            site['entity_ids'].append(e['id']);site['associations'].append(w['association'])
    for h,site in sites.items():
        site['entity_ids']=sorted(set(site['entity_ids']));site['associations']=sorted(set(site['associations']))
        site['cached_pages']=[{'url':u,'archive_path':p} for _,u,p in sorted(set(page_candidates[h]))[:3]]
        if site['url'] in cache:site['cached_pages'].insert(0,{'url':site['url'],'archive_path':cache[site['url']]})
        if not site['cached_pages']:
            p=urlsplit(site['url']);site['url']=urlunsplit(('https',p.netloc,'/','',''))
    result={'entities':list(entities.values()),'sites':list(sites.values()),'scope':'CORDIS academic/private source IDs and retained ROR education IDs. Overlapping real organisations remain separate source records; totals are not unique organisations.'}
    write(root/'plan.json',result);write(root/'page_jobs.json',[{'id':s['id'],'url':s['url'],'host':s['host']} for s in sites.values() if not s['cached_pages']]);return {'entities':len(entities),'sites':len(sites),'cached_sites':sum(bool(s['cached_pages']) for s in sites.values()),'page_jobs':sum(not s['cached_pages'] for s in sites.values()),'no_site_records':sum(not e['websites'] for e in entities.values())}


class BrandPage(HTMLParser):
    def __init__(self,page_url):
        super().__init__(convert_charrefs=True);self.base=page_url;self.header=0;self.footer=0;self.nav=0;self.items=[];self.anchor=[];self.position=0;self.skip=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.position+=1
        if tag in ('script','style'):self.skip+=1
        if tag=='header':self.header+=1
        if tag=='footer':self.footer+=1
        if tag=='nav':self.nav+=1
        if tag=='a':self.anchor.append(a.get('href',''))
        if self.skip:return
        if tag=='link' and any(t in a.get('rel','').lower().split() for t in ['icon','shortcut','apple-touch-icon']):self.add(a.get('href'),15,'website_icon')
        if tag not in ('img','image'):return
        hints=' '.join(str(a.get(k,'')) for k in ['alt','class','id','aria-label','src']).lower()
        if not re.search(r'logo|brand|logotipo|wortmarke',hints):return
        if re.search(r'partner|sponsor|client|customer|payment|wordpress|powered|captcha',hints):return
        score=40+(45 if self.header else 15 if self.nav else 0)+(15 if self.position<120 else 0)-(100 if self.footer else 0)
        if self.anchor and self.anchor[-1] in ('/','./',self.base):score+=20
        self.add(a.get('src') or a.get('data-src') or a.get('xlink:href') or a.get('href'),score,'website_logo')
    def add(self,src,score,kind):
        if not src or src.startswith('data:'):return
        value=url(urljoin(self.base,src))
        if value and not value.lower().endswith(('.js','.css','.html')):self.items.append({'url':value,'score':score,'kind':kind,'page_url':self.base})
    def handle_endtag(self,tag):
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
        if tag=='header':self.header=max(0,self.header-1)
        if tag=='footer':self.footer=max(0,self.footer-1)
        if tag=='nav':self.nav=max(0,self.nav-1)
        if tag=='a' and self.anchor:self.anchor.pop()


def plan_assets(repo,root):
    repo,root=Path(repo),Path(root);plan=json.loads((root/'plan.json').read_text());assets={};site_options={};redirects=[]
    for site in plan['sites']:
        pages=[(p['url'],repo/p['archive_path']) for p in site['cached_pages']]
        if not pages:
            meta=root/'pages'/(site['id']+'.json');raw=root/'pages'/(site['id']+'.html')
            if meta.exists():
                try:m=json.loads(meta.read_text())
                except ValueError:m={}
                if m.get('http_code') in (301,302,303,307,308):
                    dest=url(urljoin(site['url'],m.get('redirect_url','')))
                    if dest and host(dest)==site['host']:redirects.append({'id':site['id'],'url':dest,'host':site['host']})
                if m.get('http_code')==200 and raw.exists() and 'html' in (m.get('content_type') or ''):pages=[(url(m.get('url_effective')) or site['url'],raw)]
        found=[]
        for page,path in pages[:3]:
            if not path.exists():continue
            parser=BrandPage(page)
            try:
                with path.open('rb') as f:html=f.read(600000).decode('utf-8',errors='replace')
                html=re.sub(r'(?is)<(script|style)\b[^>]*>.*?</\1\s*>','',html)
                parser.feed(html)
            except Exception:continue
            found+=parser.items
        logos=sorted([x for x in found if x['kind']=='website_logo' and x['score']>=50],key=lambda x:-x['score'])[:2]
        icons=sorted([x for x in found if x['kind']=='website_icon'],key=lambda x:-x['score'])[:1]
        # Explicit fallback, never counted as a full logo.
        if not icons:icons=[{'url':'https://www.google.com/s2/favicons?domain='+site['host']+'&sz=128','score':0,'kind':'website_icon','page_url':site['url']}]
        options=[]
        for a in logos+icons:
            aid=jid(a['url']);entry=assets.setdefault(aid,{'id':aid,'url':a['url'],'site_hosts':[],'kind':a['kind']});entry['site_hosts']=sorted(set(entry['site_hosts']+[site['host']]))
            options.append({**a,'asset_id':aid})
        site_options[site['host']]=options
    write(root/'asset_jobs.json',list(assets.values()));write(root/'site_options.json',site_options);write(root/'redirect_jobs.json',redirects)
    return {'asset_jobs':len(assets),'sites_with_logo_candidates':sum(any(a['kind']=='website_logo' for a in options) for options in site_options.values()),'redirects_pending':len(redirects)}


def image_format(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'):return 'png'
    if data.startswith(b'\xff\xd8\xff'):return 'jpg'
    if data[:6] in (b'GIF87a',b'GIF89a'):return 'gif'
    if data[:4]==b'RIFF' and data[8:12]==b'WEBP':return 'webp'
    if data[:4]==b'\x00\x00\x01\x00':return 'ico'
    head=data[:300].lstrip()
    if head.startswith((b'<svg',b'<?xml')):
        if re.search(br'<!DOCTYPE|<!ENTITY',data,re.I):return None
        try:tree=ElementTree.fromstring(data)
        except ElementTree.ParseError:return None
        if tree.tag.rsplit('}',1)[-1]!='svg':return None
        for e in tree.iter():
            if e.tag.rsplit('}',1)[-1].lower() in ('script','foreignobject','iframe','object','embed','animate','set'):return None
            if re.search(r'url\s*\(\s*[\"\']?\s*(?:https?:|//|data:)', ' '.join(list(e.attrib.values())+[e.text or '']),re.I):return None
            if any(k.lower().startswith('on') or 'javascript:' in v.lower() for k,v in e.attrib.items()):return None
            if any(k.rsplit('}',1)[-1].lower() in ('href','src') and v and not v.startswith('#') for k,v in e.attrib.items()):return None
        return 'svg'
    return None


def safe_image(data):
    original=data
    if b'<!ENTITY' not in data.upper() and b'<!DOCTYPE' in data.upper():
        # Remove only a simple external SVG DTD declaration. No DTD or
        # external entity is ever resolved; image geometry remains unchanged.
        data=re.sub(br'<!DOCTYPE\s+svg\s+(?:PUBLIC|SYSTEM)\s+[^>\[]+>',b'',data,flags=re.I)
    return data,image_format(data),('removed_external_svg_doctype' if data!=original else 'none')


def compile_registry(repo,root,output):
    import shutil,datetime as dt
    repo,root,output=Path(repo),Path(root),Path(output)
    plan=json.loads((root/'plan.json').read_text());options=json.loads((root/'site_options.json').read_text());jobs=json.loads((root/'asset_jobs.json').read_text())
    output.mkdir(parents=True,exist_ok=True);destination=output/'web/assets/organisations';destination.mkdir(parents=True,exist_ok=True)
    assets={};asset_sources={};failures=collections.Counter();hash_hosts=collections.defaultdict(set)
    for j in jobs:
        raw=root/'assets'/(j['id']+'.bin');meta=root/'assets'/(j['id']+'.json')
        try:m=json.loads(meta.read_text())
        except (OSError,ValueError):m={}
        if m.get('http_code')!=200 or m.get('exitcode',0)!=0 or not raw.exists():failures['http_or_download_failure']+=1;continue
        original=raw.read_bytes();data,fmt,transformation=safe_image(original)
        if not fmt:failures['unsupported_or_unsafe_image']+=1;continue
        sha=hashlib.sha256(data).hexdigest();hash_hosts[sha].update(j['site_hosts'])
        target=destination/(sha[:32]+'.'+fmt)
        asset_sources.setdefault(str(target.relative_to(output)),raw)
        assets[j['id']]={'asset_url':j['url'],'retrieved_at':dt.datetime.fromtimestamp(meta.stat().st_mtime,dt.timezone.utc).isoformat(),'cache_key':j['id'],'file':str(target.relative_to(output)),'sha256':sha,'format':fmt,'kind':j['kind'],'verification':'signature_checked_identity_not_visually_reviewed','source_sha256':hashlib.sha256(original).hexdigest(),'transformation':transformation}
    # Shared platform placeholders must not masquerade as organisation identities.
    quarantined={sha for sha,hosts in hash_hosts.items() if len(hosts)>=12}
    site_assets={}
    for site in plan['sites']:
        out=[]
        for opt in options.get(site['host'],[]):
            a=assets.get(opt['asset_id'])
            if not a:continue
            if a['sha256'] in quarantined:continue
            out.append({**a,'page_url':opt['page_url'],'score':opt['score']})
        site_assets[site['host']]=out
    # The manually researched batch has exact entity bindings, independent of
    # automated name-based website discovery. These are logos, never favicons.
    official=[];override_path=root/'official_overrides.json'
    if override_path.exists():official=json.loads(override_path.read_text())
    overrides={}
    for a in official:
        raw=Path(a['local_file']);raw=raw if raw.is_absolute() else repo/raw;original=raw.read_bytes();data,fmt,transformation=safe_image(original)
        if not fmt:raise ValueError('Invalid inspected logo '+str(raw))
        sha=hashlib.sha256(data).hexdigest();target=destination/(sha[:32]+'.'+fmt);target.write_bytes(data)
        result={k:v for k,v in a.items() if k not in ('entity_ids','local_file')}
        result.update(retrieved_at=dt.datetime.fromtimestamp(raw.stat().st_mtime,dt.timezone.utc).isoformat(),file=str(target.relative_to(output)),sha256=sha,source_sha256=hashlib.sha256(original).hexdigest(),transformation=transformation,format=fmt,kind='official_logo',verification='official_page_identity_inspected')
        a.update(file=result['file'],sha256=sha,source_sha256=result['source_sha256'],transformation=transformation)
        for key in a['entity_ids']:overrides[key]=result
    records=[]
    trusted={'ror_source_website','cordis_source_website','cordis_site_observation','inspected_academic_source','inspected_market_source'}
    for e in plan['entities']:
        candidates=[]
        for w in e['websites']:
            for a in site_assets.get(host(w['url']),[]):
                candidates.append({**a,'website':w['url'],'association':w['association'],'display_eligible':w['association'] in trusted and (a['kind']=='website_icon' or a['score']>=100)})
        selected=overrides.get(e['id'])
        if selected:selected={**selected,'display_eligible':True,'association':'inspected_exact_entity','website':selected['page_url']}
        else:
            candidates.sort(key=lambda a:(not a['display_eligible'],a['kind']!='website_logo',-a['score']))
            selected=next((a for a in candidates if a['display_eligible']),None)
        status='no_source_website' if not e['websites'] else 'no_usable_asset'
        if candidates:status='identity_review_needed'
        if selected:status='official_logo_inspected' if selected['kind']=='official_logo' else ('source_linked_logo_candidate' if selected['kind']=='website_logo' else 'website_icon_only')
        records.append({'id':e['id'],'name':e['name'],'names':sorted(set(e['names']+[e['name']])),'country':e['country'],'roles':e['roles'],'status':status,'websites':e['websites'],'selected':selected,'candidates':candidates})
    required={e['selected']['file'] for e in records if e['selected']}
    for file in required:
        target=output/file
        if not target.exists():
            original=asset_sources[file].read_bytes();data,fmt,transformation=safe_image(original);target.write_bytes(data)
    for file in destination.iterdir():
        if str(file.relative_to(output)) not in required:file.unlink()
    for e in records:
        for a in e['candidates']:
            if a.get('file') not in required:a.pop('file',None)
    path=output/'data/organisation_logos.jsonl.gz';path.parent.mkdir(parents=True,exist_ok=True)
    # Deterministic gzip header; source timestamps belong in provenance.
    with path.open('wb') as raw:
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as z:
            for e in records:z.write((json.dumps(e,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    report={'generated_at':dt.datetime.now(dt.timezone.utc).isoformat(),'scope':plan['scope'],'source_records':len(records),'source_sites':len(plan['sites']),'records_with_full_logo_candidates':sum(bool(e['selected'] and e['selected']['kind']=='official_logo') or any(a['kind']=='website_logo' for a in e['candidates']) for e in records),'records_with_any_image':sum(bool(e['selected'] or e['candidates']) for e in records),'status_counts':dict(collections.Counter(e['status'] for e in records)),'by_role':{role:dict(collections.Counter(e['status'] for e in records if role in e['roles'])) for role in ['academic','market','ror_education']},'signature_checked_assets':len(assets),'published_asset_files':len(required),'published_asset_bytes':sum((output/f).stat().st_size for f in required),'inspected_profiles':len(official),'quarantined_shared_image_hashes':len(quarantined),'download_failures':dict(failures),'inspected_override_source_records':len(overrides),'academic_website_search':json.loads((root/'academic_search_summary.json').read_text()) if (root/'academic_search_summary.json').exists() else {},'notes':['Source records overlap; totals are not unique legal organisations.','Automated header image candidates are not visually reviewed logos. Icons remain icons.','Unreviewed name-discovered websites never receive display eligibility.','All retained source records have a status; unresolved records are not claimed complete.','Source website association does not imply affiliation, endorsement or logo-use permission.']}
    write(output/'reports/organisation_logo_coverage.json',report)
    write(output/'data/inspected_organisation_logos.json',{'assets':[{k:v for k,v in a.items() if k!='local_file'} for a in official]})
    return report


class LogoRegistry:
    """Resolve exact source IDs first; ambiguous name/country aliases fail closed."""
    def __init__(self,path):
        self.records={};self.aliases=collections.defaultdict(set)
        if not Path(path).exists():return
        for e in rows(path):
            self.records[e['id']]=e
            for n in e['names']:self.aliases[(normal(n),e['country'])].add(e['id'])
    def lookup(self,source_id=None,name='',country=''):
        if source_id:
            e=self.records.get(source_id)
            if e is None:return {}
        else:
            keys=self.aliases.get((normal(name),country),set());found=[self.records[k] for k in keys]
            choices=[r['selected'] for r in found if r.get('selected')]
            if len(choices)!=len(found) or not choices or len({a['sha256'] for a in choices})!=1:return {}
            e=found[0]
        a=e.get('selected')
        if not a or not a.get('display_eligible'):return {}
        file=a.get('file','')
        if not re.fullmatch(r'web/assets/organisations/[a-f0-9]{32}\.(png|jpg|gif|webp|ico|svg)',file):return {}
        return {'logo_url':'/'+file.removeprefix('web/'),'logo_kind':a['kind'],'logo_source_url':a['page_url'],'logo_verification':a['verification'],'logo_background':a.get('background','light')}

def curl_config(root,kind):
    """Emit bounded, resumable curl operations; this function performs no HTTP."""
    root=Path(root)
    if kind in ('asset_redirect','asset_retry'):
        jobs=[]
        for j in json.loads((root/'asset_jobs.json').read_text()):
            meta=root/'assets'/(j['id']+'.json')
            if not meta.exists():continue
            try:m=json.loads(meta.read_text())
            except ValueError:continue
            if kind=='asset_redirect' and m.get('http_code') not in (301,302,303,307,308):continue
            if kind=='asset_retry' and not (m.get('http_code')==200 and m.get('exitcode') in (92,56,18,28)):continue
            dest=url(m.get('redirect_url') if kind=='asset_redirect' else m.get('url_effective'));origin=host(j['url'])
            allowed=dest and (host(dest)==origin or origin=='google.com' and host(dest) in ['t0.gstatic.com','t1.gstatic.com','t2.gstatic.com','t3.gstatic.com'])
            if allowed:jobs.append({**j,'url':dest})
        write(root/(kind+'_jobs.json'),jobs)
    else:jobs=json.loads((root/(kind+'_jobs.json')).read_text())
    folder='assets' if kind.startswith('asset') else 'pages';ext='.bin' if folder=='assets' else '.html';parts=[]
    for j in jobs:
        meta=root/folder/(j['id']+'.json')
        if kind in ('page','asset') and meta.exists():continue
        transfer=url(j['url'])
        if not transfer:continue
        parts.append('\n'.join(['url = '+json.dumps(transfer),'output = '+json.dumps(str(root/folder/(j['id']+ext))),'write-out = '+json.dumps('%output{'+str(meta)+'}%{json}'),'max-redirs = 0','connect-timeout = 4','max-time = 10','max-filesize = 1500000','proto = "=https,http"','proto-redir = "=https,http"','http1.1','silent','no-show-error','fail']))
    path=root/(kind+'.curl');path.write_text('\nnext\n'.join(parts)+'\n')
    return {'transfers':len(parts),'config':str(path)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','assets','compile','curl-config']);p.add_argument('--repo',type=Path,default=ROOT);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path);p.add_argument('--kind',choices=['page','asset','redirect','asset_redirect','asset_retry'],default='asset');a=p.parse_args();result=prepare(a.repo,a.root) if a.action=='prepare' else plan_assets(a.repo,a.root) if a.action=='assets' else curl_config(a.root,a.kind) if a.action=='curl-config' else compile_registry(a.repo,a.root,a.output or a.repo);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
