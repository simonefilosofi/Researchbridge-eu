"""Index the entire market catalogue with explicit, source-preserving evidence levels.

Reviewed descriptions remain reviewed. Automatically checked website evidence and
consortium participation are separate discovery evidence, never new human reviews.
"""
import argparse
import collections
import datetime as dt
import gzip
import hashlib
import json
import re
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

try:
    from .collect_market_web_evidence import Page, public_url, EXCLUDED, EMAIL
except ImportError:
    from collect_market_web_evidence import Page, public_url, EXCLUDED, EMAIL

ROOT = Path(__file__).resolve().parent.parent
DB_NAME = 'market_discovery_expanded.db'
LEGAL = set('sa sas srl sro spa sl slu ltd limited llc inc incorporated gmbh ag bv nv oy ab as aps plc kg co kgaa se sarl sprl pty company corporation'.split())
GENERIC = set('the and of for de del di da des der die das la le el en et und company group international research institute technology technologies university european europe'.split())
DIRECTORIES = ('wikipedia.org','linkedin.com','facebook.com','researchgate.net','bloomberg.com','northdata.com','einforma.pt','allbiz.fr','cnmv.es','cordis.europa.eu','ec.europa.eu','europa.eu','crunchbase.com','companyhouse.de','empresia.es','iberinform.es','dnb.com','zoominfo.com','clearwebstats.com','rocketreach.co','signalhire.com','kompass.com','opencorporates.com','glassdoor.com','indeed.com')
BAD_TEXT = re.compile(r'cookie|privacy policy|datenschutz|aviso legal|datos identificativos|conditions g.n.rales|terms (?:and conditions|of use)|all rights reserved|access denied|enable javascript|just another wordpress|domain.{0,30}(?:sale|expired)|404 not found|captcha|mentions l.gales', re.I)
BAD_ROUTE = re.compile(r'/(?:privacy|legal|impressum|aviso-legal|datenschutz|terms|cookies?|news|blog|events?)(?:[/.-]|$)', re.I)
CAPABILITY = re.compile(r'develop|manufactur|produc|provid|deliver|speciali[sz]|suppl|design|engineer|consult|commerciali[sz]|solutions?|services?|fourn|fabri|con[çc]o|d[eé]velop|entwick|herstell|bietet|anbiet|speziali|svilupp|offri|forni|dise[nñ]|desarroll|ofrec|realizz|produce|invest(?:s|ing|ment)|operat|expertise|competenc|capabilit|portfolio',re.I)
FORM_TEXT = re.compile(r'(?:field.{0,12}required|bereich der anfrage|submit (?:the )?form|your (?:name|email).{0,40}your (?:name|email)|address:.{0,100}phone:)',re.I)
GENERAL_MAIL = re.compile(r'^(?:info|contact|contacto|kontakt|hello|office|general|enquiries|inquiries|research|innovation|partnerships|business)(?:[._-][a-z]{2,5})?$', re.I)


def normal(value):
    value = ''.join(c for c in unicodedata.normalize('NFKD', value or '') if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[^\W_]+', value.casefold()))


def names_for(entity):
    out = []
    for name in entity.get('names', [entity['name']]):
        words = normal(name).split()
        while words and words[-1] in LEGAL:
            words.pop()
        if words:
            out.append(' '.join(words))
    return sorted(set(out))


def host(url):
    return (urlsplit(url).hostname or '').casefold().removeprefix('www.')


def directory(url):
    h = host(url)
    return any(h == d or h.endswith('.' + d) for d in DIRECTORIES)


def text_identity(aliases, text):
    text = ' ' + normal(text) + ' '
    return any(len(a) >= 5 and any(w not in GENERIC and len(w) >= 3 for w in a.split()) and ' ' + a + ' ' in text for a in aliases)


def ownership_names(html, page_url):
    """Read declared organisation identity; never interpret JSON-LD as code."""
    out = []
    for raw in re.findall(r'<script\b[^>]*type=[\"\']application/ld\+json[\"\'][^>]*>(.*?)</script\s*>', html, re.I | re.S)[:12]:
        try:
            pending = [json.loads(raw)]
        except (ValueError, RecursionError):
            continue
        steps = 0
        while pending and steps < 200:
            item = pending.pop(); steps += 1
            if isinstance(item, list):
                pending.extend(item[:100])
            elif isinstance(item, dict):
                types = item.get('@type', [])
                types = [types] if isinstance(types, str) else types
                own_url = item.get('url')
                if isinstance(types, list) and any(t in ('Organization','Corporation','LocalBusiness','ProfessionalService','ResearchOrganization') for t in types):
                    if isinstance(own_url, str) and host(own_url) == host(page_url):
                        out.extend(v for k in ('legalName','name') if isinstance((v := item.get(k)), str))
                pending.extend(v for v in item.values() if isinstance(v, (dict,list)))
    return out


def useful(text):
    return isinstance(text, str) and 60 <= len(text.strip()) <= 2200 and len(text.split()) >= 9 and not BAD_TEXT.search(text) and not FORM_TEXT.search(text) and bool(CAPABILITY.search(text))


def load_rows(path, query):
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute(query)]


def write_gzip(path, rows):
    with Path(path).open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as out:
        for row in rows:
            out.write((json.dumps(row, ensure_ascii=False, separators=(',',':')) + '\n').encode())


def read_gzip(path):
    with gzip.open(path, 'rt') as f:
        for line in f:
            yield json.loads(line)


def inspect_observation(root, observation, aliases, listed_hosts):
    """Conservative automatic checks, explicitly short of legal verification."""
    url = public_url(observation['url'])
    if not url or directory(url):
        return None, 'directory_or_invalid_url'
    path = root / observation['archive_path']
    if not path.is_file():
        return None, 'missing_archive'
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != observation['sha256']:
        return None, 'archive_hash_mismatch'
    html = raw[:1500000].decode('utf-8', errors='replace')
    owners = ownership_names(html, url)
    clean = re.sub(r'<(script|style)\b[^>]*>.*?</\1\s*>', '', html, flags=re.I | re.S)
    page = Page()
    try:
        page.feed(clean)
    except Exception:
        return None, 'unparseable_page'
    title = ' '.join(page.title)
    identity = 'declared_organisation_identity' if any(text_identity(aliases, n) for n in owners) else None
    if not identity and text_identity(aliases, title):
        identity = 'name_in_site_title'
    if not identity and host(url) in listed_hosts:
        distinctive = {w for a in aliases for w in a.split() if len(w) >= 4 and w not in GENERIC and w not in LEGAL}
        brand = any(w in normal(title).split() and w in normal(host(url)).replace(' ', '') for w in distinctive)
        if brand:
            identity = 'cordis_site_and_brand_candidate'
    if identity == 'name_in_site_title' and host(url) not in listed_hosts:
        brand_tokens={w for a in aliases for w in a.split() if len(w)>=5 and w not in GENERIC and w not in LEGAL}
        if not any(w in normal(host(url)).replace(' ','') for w in brand_tokens):
            identity=None
    if not identity:
        return None, 'identity_not_supported'
    # A legal or news page may establish identity, but is not a business description.
    descriptions = []
    if not BAD_ROUTE.search(urlsplit(url).path):
        if useful(page.description):
            descriptions.append(page.description.strip())
        descriptions.extend(p for p in page.paragraphs if useful(p))
    return {'observation':observation,'identity':identity,'title':title,'owners':owners,'descriptions':descriptions[:6],'published_emails':set(EMAIL.findall(html)) | set(page.published_encoded_emails)}, None


def website_profile(root, entity, observations, listed_hosts, held_identity, counters):
    if held_identity:
        counters['explicit_identity_hold'] += 1
        return None
    inspected = []
    aliases = names_for(entity)
    for o in observations:
        item, failure = inspect_observation(root, o, aliases, listed_hosts)
        if failure:
            counters[failure] += 1
        else:
            inspected.append(item)
    candidates = [(item, text) for item in inspected for text in item['descriptions']]
    if not candidates:
        return None
    # Prefer a self-description mentioning the organisation on its source-listed site.
    def score(pair):
        item, text = pair
        return (host(item['observation']['url']) in listed_hosts,
                item['identity'] == 'declared_organisation_identity',
                text_identity(aliases, text),
                item['observation'].get('description') == text,
                min(len(text), 900))
    item, description = max(candidates, key=score)
    o = item['observation']; sid = 'market-web:' + hashlib.sha256((entity['id'] + o['url']).encode()).hexdigest()[:24]
    source = {'id':sid,'url':o['url'],'observed_at':o['observed_at'],'source_kind':'automatically_checked_organisation_website',
              'sha256':o['sha256'],'archive_path':o['archive_path'],'excerpt':description,'identity_check':item['identity'],
              'review':'automated_source_checks_not_human_review'}
    contacts = []; contact_sources = []
    for checked in inspected:
        co = checked['observation']
        if host(co['url']) != host(o['url']):
            continue
        for email in co.get('emails', []):
            address = email['email']; local, _, domain = address.rpartition('@')
            if address.casefold() not in {e.casefold() for e in checked['published_emails']}:
                counters['email_not_in_archive'] += 1; continue
            if not GENERAL_MAIL.fullmatch(local) or EXCLUDED.search(address):
                counters['email_not_general_contact'] += 1; continue
            if domain.casefold() != host(co['url']) and not host(co['url']).endswith('.' + domain.casefold()):
                counters['email_domain_mismatch'] += 1; continue
            if re.search(r'privacy|press|recruit|syndicat|trade union|data protection|webmaster|vulnerabil', email.get('context',''), re.I):
                counters['email_unsuitable_context'] += 1; continue
            if any(c['value'] == address for c in contacts):
                continue
            csid = 'market-contact:' + hashlib.sha256((entity['id'] + co['url'] + address).encode()).hexdigest()[:24]
            contact_sources.append({'id':csid,'url':co['url'],'observed_at':co['observed_at'],'source_kind':'published_general_contact_automated_checks',
                'sha256':co['sha256'],'archive_path':co['archive_path'],'excerpt':email.get('context',''),'review':'automated_source_checks_not_human_review'})
            contacts.append({'kind':'email','value':address,'purpose':'Published general enquiry / routing contact',
                'scope':'Automatically source-checked general address; role, exact entity ownership and deliverability need your review. Not a verified research or investment contact.',
                'source_id':csid,'observed_at':co['observed_at'],'recipient_approved':False,'requires_user_review':True,'deliverability':'not_tested'})
            if len(contacts) == 2:
                break
        if len(contacts) == 2:
            break
    return {'description':description,'source':source,'contact_sources':contact_sources,'contacts':contacts,'identity':item['identity']}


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


def build(root=ROOT, output=None, database=None, as_of=None):
    root = Path(root); output = Path(output or root/'data/market'); output.mkdir(parents=True, exist_ok=True)
    database = Path(database or root/'runtime'/DB_NAME); as_of = as_of or dt.date.today().isoformat()
    original = json.loads((root/'data/market/matching_corpus.json').read_text())
    reviewed = {p['market_id']:p for p in original['entities']}
    sources = {s['id']:s for s in original['sources']}
    decisions = json.loads((root/'data/market/corpus_review_decisions.json').read_text())['reviews']
    held = {p['market_id'] for p in decisions if p['decision'] in ('identity_pending','reject')}
    catalog = root/'runtime/market_profiles.db'
    entities = load_rows(catalog,'SELECT * FROM market_candidates ORDER BY id')
    projects = {p['project_id']:p for p in load_rows(catalog,'SELECT * FROM project_descriptions')}
    by_market = collections.defaultdict(dict)
    for link in load_rows(catalog,'SELECT market_id,project_id,academic_id,academic_participations_json,market_participations_json FROM links ORDER BY market_id,project_id,academic_id'):
        item = by_market[link['market_id']].setdefault(link['project_id'],{'academic_participants':{},'market_participations':json.loads(link['market_participations_json'])})
        for a in json.loads(link['academic_participations_json']):
            item['academic_participants'][link['academic_id']] = {'id':link['academic_id'],**a}
    listed = collections.defaultdict(set)
    for o in load_rows(catalog,'SELECT DISTINCT market_id,website FROM source_observations WHERE website IS NOT NULL'):
        if public_url(o['website']):
            listed[o['market_id']].add(host(o['website']))
    observations = collections.defaultdict(dict)
    for file in ('runtime/market_source_web_evidence_v2.db','runtime/market_discovered_evidence.db'):
        for row in load_rows(root/file,'SELECT observation_json FROM observations'):
            o = json.loads(row['observation_json']); observations[o['market_id']][o['url']] = o
    counters = collections.Counter(); states = collections.Counter(); contact_states = collections.Counter()
    records = []; passages = []; audit = []
    for entity in entities:
        mid = entity['id']; entity['names'] = json.loads(entity['source_names_json'])
        references = []
        for pid, link in by_market[mid].items():
            p = projects.get(pid)
            if not p:
                counters['missing_project_description'] += 1; continue
            sid = 'cordis-project:' + pid
            source = sources.setdefault(sid,{'id':sid,'url':p['source_url'],'observed_at':p['source_updated_at'],'source_kind':'cordis_project_objective',
                'excerpt':p['objective'],'title':p['title'],'project_id':pid,'start_date':p['start_date'],'end_date':p['end_date'],
                'review':'source_catalogue_project_evidence_not_organisation_capability'})
            scheduled = p['status'] == 'SIGNED' and p['start_date'] <= as_of <= p['end_date']
            active = any(str(a.get('ended','false')).casefold() != 'true' for a in link['market_participations'])
            reference = {'project_id':pid,'title':p['title'],'source_id':sid,'source_url':p['source_url'],'start_date':p['start_date'],'end_date':p['end_date'],
                'scheduled_current':scheduled and active,'academic_participants':list(link['academic_participants'].values()),'market_participations':link['market_participations']}
            references.append(reference)
            passages.append((mid,sid,'project_participation',entity['name']+'\n'+p['title']+'\n'+p['keywords']+'\n'+p['objective']))
        if not references:
            raise ValueError('Candidate has no retained project evidence: '+mid)
        references.sort(key=lambda p:(p['scheduled_current'],p['end_date'],p['project_id']),reverse=True)
        current_count = sum(p['scheduled_current'] for p in references)
        if mid in reviewed:
            record = dict(reviewed[mid]); record['evidence_level'] = 'reviewed_description'
        else:
            profile = website_profile(root,entity,list(observations[mid].values()),listed[mid],mid in held,counters)
            ref = references[0]
            record = {'market_id':mid,'display_name':entity['name'],'country':entity['country'],'entity_type':'organisation',
                'description_source_id':ref['source_id'],'description_source_url':ref['source_url'],'source_ids':[ref['source_id']],
                'contacts':[],'contact_state':'official_page_or_form_available','recipient_approved':False,'send_ready':False}
            if profile:
                source = profile['source']; sources[source['id']] = source
                sources.update((s['id'],s) for s in profile['contact_sources'])
                record.update(description=profile['description'],description_source_id=source['id'],description_source_url=source['url'],
                    source_ids=[source['id']]+[s['id'] for s in profile['contact_sources']],contacts=profile['contacts'],
                    contact_state='published_general_email_requires_review' if profile['contacts'] else 'official_page_or_form_available',
                    evidence_level='automatically_source_checked_description',
                    identity_note='Automatic website/name/provenance checks passed ('+profile['identity']+'). This is not a human review or independent legal-entity verification; the website may describe a group rather than this exact subsidiary.',
                    review_gaps=['Organisation identity and capability scope require confirmation.','Current interest, resource access and contact suitability are unconfirmed.'])
            else:
                record.update(description='CORDIS records '+entity['name']+' as a participant in research projects with academic organisations. No qualified organisation-level description is available. Project objectives describe consortium work, not this organisation\'s specific capabilities or investor role.',
                    evidence_level='project_participation_only',identity_note='Source PIC/name/country and project participation are retained. Company website identity, specific capabilities and willingness to engage are not established.',
                    review_gaps=['Project participation is not proof that the organisation supplies the methods, facilities or products described in the consortium objective.','No qualified organisation description or reviewed email is available.','Confirm the specific organisational role and a suitable contact before outreach.'])
        record.update(searchable=True,current_project_count=current_count,current_link_as_of=as_of,project_links=references,
            project_evidence_scope='Source-linked consortium participation. Scheduled dates are not confirmation of present activity, availability, university agreements or capability ownership.')
        if not record['contacts']:
            record['contacts'] = [{'kind':'official_page','value':record['description_source_url'],'purpose':'Source page for further contact research',
                'scope':'Not an email or approved recipient. A project page concerns the consortium, not a company-specific contact route.','source_id':record['description_source_id'],'recipient_approved':False}]
        states[record['evidence_level']] += 1; contact_states[record['contact_state']] += 1; records.append(record)
        audit.append({'market_id':mid,'name':entity['name'],'evidence_level':record['evidence_level'],'contact_state':record['contact_state'],
            'website_observations_considered':len(observations[mid]),'explicit_identity_hold':mid in held,'project_links':len(references),'current_project_links':current_count,
            'selected_source_id':record['description_source_id'],'new_human_review_created':False,'recipient_approved':False})
    report = {'version':2,'built_at':dt.datetime.now(dt.timezone.utc).isoformat(),'as_of':as_of,'source_catalogue_snapshot':'2026-11-18',
        'searchable_organisations':len(records),'evidence_levels':dict(states),'contact_states':dict(contact_states),'project_passages':len(passages),
        'organisation_descriptions':sum(r['evidence_level'] != 'project_participation_only' for r in records),'sources':len(sources),'automatic_check_exclusions':dict(counters),
        'recipient_approvals_created':0,'emails_sent':0,'new_human_reviews_created':0,'new_embeddings':0,
        'recommendable_organisations':sum(recommendation_eligible(r) for r in records),
        'recommendable_evidence_levels':dict(collections.Counter(r['evidence_level'] for r in records if recommendation_eligible(r))),
        'recommendation_policy':'Suggested market profiles require an organisation-level description AND a sourced email route. Incomplete records remain stored for enrichment.',
        'policy':'All retained organisations are searchable. Reviewed descriptions, automatic website checks and project-only leads remain distinct. Neither participation nor an automatic name match proves capability, current interest or legal identity.'}
    create_database(database,records,sources,report,passages)
    write_gzip(output/'expanded_matching_entities.jsonl.gz',records); write_gzip(output/'expanded_matching_sources.jsonl.gz',sources.values())
    write_gzip(output/'expanded_matching_passages.jsonl.gz',({'market_id':m,'source_id':s,'kind':k,'text':t} for m,s,k,t in passages))
    write_gzip(output/'expanded_matching_audit.jsonl.gz',audit)
    (output/'expanded_matching_snapshot.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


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
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('action',choices=['build','restore','search']); p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--db',type=Path); p.add_argument('--query',default=''); p.add_argument('--as-of'); a = p.parse_args()
    result = build(a.root,database=a.db,as_of=a.as_of) if a.action == 'build' else restore(a.root,a.db) if a.action == 'restore' else search(a.db or a.root/'runtime'/DB_NAME,a.query)
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__ == '__main__':
    main()
