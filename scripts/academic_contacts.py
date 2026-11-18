"""Import reviewed public contact evidence without changing frozen V4 contact tools."""
import argparse
import base64
import datetime as dt
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sqlite3
import urllib.parse
try:
    from .contacts import ContactBook, Page, EMAIL, extract
    from .application_store import ApplicationStore, encode, now, validate_message
    from .verify_proposal import digest
except ImportError:
    from contacts import ContactBook, Page, EMAIL, extract
    from application_store import ApplicationStore, encode, now, validate_message
    from verify_proposal import digest
ROOT=Path(__file__).resolve().parent.parent
REGISTRY=ROOT/'data/academic_contact_sources.json'
DATABASE=ROOT/'runtime/academic_contacts.db'


class PublicEmailMarkup(HTMLParser):
    """Decode only standard, publicly displayed mail links, never execute scripts."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.emails=set();self.hidden=0

    def add(self, value):
        if value.lower().startswith('mailto:'):
            value=urllib.parse.unquote(value[7:].split('?',1)[0]).strip()
        try:
            validate_message(value,'Contact','Contact')
            self.emails.add(value)
        except ValueError:
            pass

    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag in ('script','style','noscript','template'):self.hidden+=1
        if self.hidden:return
        self.add(attrs.get('href',''))
        try:
            if attrs.get('data-cfemail'):
                data=bytes.fromhex(attrs['data-cfemail'])
                self.add(bytes(c^data[0] for c in data[1:]).decode('utf-8'))
            if attrs.get('data-mailto-token') and attrs.get('data-mailto-vector'):
                shift=int(attrs['data-mailto-vector'])
                if abs(shift)<=20:
                    decoded=[]
                    for char in attrs['data-mailto-token']:
                        value=ord(char)
                        for low,high in ((43,58),(64,90),(97,122)):
                            if low<=value<=high:
                                value=(value-low-shift)%(high-low+1)+low;break
                        decoded.append(chr(value))
                    link=''.join(decoded)
                    if link.lower().startswith('mailto:'):self.add(link)
            if attrs.get('data-encoded') and 'js--decode' in attrs.get('class','').split():
                decoded=base64.b64decode(attrs['data-encoded'],validate=True).decode('utf-8')
                # Groningen public email spans contain one small mailto anchor.
                if len(decoded)<1000:
                    match=re.fullmatch(r'\s*<a\s+href=[\"\'](mailto:[^\"\']+)[\"\'][^>]*>[^<]*</a>\s*',decoded)
                    if match:self.add(html.unescape(match.group(1)))
        except (ValueError,UnicodeError,IndexError):
            pass

    def handle_endtag(self,tag):
        if tag in ('script','style','noscript','template') and self.hidden:self.hidden-=1


def reviewed_html(raw, source):
    """Retain visible context, allowing only explicitly reviewed published addresses."""
    page=Page();page.feed(raw)
    markup=PublicEmailMarkup();markup.feed(raw)
    text=' '.join(page.parts)
    found=set(page.emails+EMAIL.findall(text))|markup.emails
    wanted=set(source.get('annotations',{}))
    for address,annotation in source.get('annotations',{}).items():
        if not all(word.casefold() in text.casefold() for word in annotation['required_text']):
            raise ValueError('Contact role text absent from source: '+address)
    missing=wanted-found
    if missing:raise ValueError('Reviewed email absent from source: '+', '.join(sorted(missing)))
    # Avoid the generic extractor's first-50-address limit and unrelated footer recipients.
    text=EMAIL.sub('[other published address]',text)
    links=' '.join('<a href="mailto:'+html.escape(address,quote=True)+'">'+html.escape(address)+'</a>' for address in sorted(wanted))
    return '<main>'+html.escape(text)+'</main><section>'+links+'</section>'


def import_archive(db_path=DATABASE, registry=REGISTRY, archive=None):
    data=json.loads(Path(registry).read_text())
    store=ApplicationStore(db_path);book=ContactBook(store,registry)
    archive=Path(archive or ROOT/'runtime/contact_research/raw')
    results=[]
    with store.connection(True) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS academic_contact_sources(source_id TEXT PRIMARY KEY,raw_sha256 TEXT,normalised_sha256 TEXT,retrieval_method TEXT,checked_at TEXT)')
    prepared={}
    for source in data['sources']:
        path=archive/source['archive_file']
        normalised=reviewed_html(path.read_text(),source)
        prepared[source['id']]=normalised
        with store.connection(True) as conn:
            conn.execute('INSERT OR REPLACE INTO academic_contact_sources VALUES(?,?,?,?,?)',(source['id'],hashlib.sha256(path.read_bytes()).hexdigest(),hashlib.sha256(normalised.encode()).hexdigest(),source.get('retrieval_method','live_https_html_then_public_email_decoding'),source['retrieved_at']))
    for entity in dict.fromkeys(s['entity_id'] for s in data['sources']):
        # These are retained snapshots, not a new network check on each import.
        results.append(book.discover(entity,fetcher=lambda current:prepared[current['id']],origin='replay'))
    entities={r['entity_id']:r for r in results}
    suggestions=[r for entity in entities for r in book.suggest(entity,'academic')]
    return {'checked_at':now(),'entities':len(entities),'email_routes':sum(r['contact_type']=='email' for r in suggestions),
        'page_routes':sum(r['contact_type']!='email' for r in suggestions),'results':list(entities.values()),
        'notice':'Publicly published contacts and routing offices only; no deliverability, interest or project-team association is verified. No messages sent.'}


def matching_entities(participants, registry):
    """Exact source name AND country; never fuzzy-match a university or lab."""
    pairs={(p.get('name'),p.get('country')) for p in participants}
    return {entity['entity_id'] for entity in registry['entities'] if any((name,entity['country']) in pairs for name in entity['source_names'])}


def scoped_suggestions(book, entities, text):
    """Only show specialist units when a simple disclosed topic guard matches."""
    text=text.casefold()
    suggestions=[]
    for entity in sorted(entities):
        for record in book.suggest(entity,'academic'):
            source=book.sources[record['source_id']]
            terms=source.get('topic_terms',[])
            if terms and not any(term.casefold() in text for term in terms):continue
            record['coverage_note']=source.get('coverage_note','Institutional research or innovation routing; not a verified project-team contact.')
            record['source_retrieved_at']=source.get('retrieved_at')
            suggestions.append(record)
    return suggestions


def seed_contacts(store, source_db=DATABASE):
    """Merge a retained contact DB without replacing application or approval data."""
    source_db=Path(source_db)
    if not source_db.exists():return
    from contextlib import closing
    with closing(sqlite3.connect(source_db.resolve().as_uri()+'?mode=ro',uri=True)) as old, store.connection(True) as conn:
        conn.executemany('INSERT OR IGNORE INTO contacts VALUES(?,?,?,?,?,?)',old.execute('SELECT * FROM contacts'))
        for row in old.execute('SELECT source_id,checked_at,status,origin,source_hash,error FROM contact_checks'):
            if not conn.execute('SELECT 1 FROM contact_checks WHERE source_id=? AND checked_at=? AND status=? AND origin=? AND source_hash IS ? AND error IS ?',row).fetchone():
                conn.execute('INSERT INTO contact_checks(source_id,checked_at,status,origin,source_hash,error) VALUES(?,?,?,?,?,?)',row)


def link_catalogue_contacts(db_path, catalogue, entities_path):
    """Link institutional contact routes to exact retained project participations."""
    from contextlib import closing
    registry=json.loads(Path(entities_path).read_text())
    with closing(sqlite3.connect(Path(db_path))) as destination, closing(sqlite3.connect(Path(catalogue).resolve().as_uri()+'?mode=ro',uri=True)) as source:
        available={r[0] for r in destination.execute('SELECT DISTINCT entity_id FROM contacts')}
        links=[];entities=[]
        for entity in registry['entities']:
            if entity['entity_id'] not in available:continue
            identifiers=set(entity['organisation_ids']);names=set(entity['source_names'])
            rows=source.execute('SELECT DISTINCT project_id,organisation_id,name FROM participations WHERE country=? AND activity_type=?',(entity['country'],'HES'))
            links.extend((project,entity['entity_id'],'institutional_route_only') for project,identifier,name in rows if identifier in identifiers and name in names)
            entities.append((entity['entity_id'],entity['name'],entity['country'],encode(entity['organisation_ids']),encode(entity['source_names'])))
        with destination:
            destination.execute('CREATE TABLE IF NOT EXISTS academic_entities(entity_id TEXT PRIMARY KEY,name TEXT,country TEXT,organisation_ids_json TEXT,source_names_json TEXT)')
            destination.execute('CREATE TABLE IF NOT EXISTS project_contact_routes(project_id TEXT,entity_id TEXT,relationship TEXT,PRIMARY KEY(project_id,entity_id))')
            destination.execute('DELETE FROM project_contact_routes')
            destination.executemany('INSERT OR REPLACE INTO academic_entities VALUES(?,?,?,?,?)',entities)
            destination.executemany('INSERT OR IGNORE INTO project_contact_routes VALUES(?,?,?)',links)
        return {'universities':len(entities),'project_institution_links':destination.execute('SELECT count(*) FROM project_contact_routes').fetchone()[0],
            'projects_all_dates':destination.execute('SELECT count(distinct project_id) FROM project_contact_routes').fetchone()[0],
            'relationship':'Institutional route only; no project-team/PI relationship established. Historical participations remain historical.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,default=DATABASE)
    parser.add_argument('--sources',type=Path,default=REGISTRY)
    parser.add_argument('--archive',type=Path,default=ROOT/'runtime/contact_research/raw')
    parser.add_argument('--catalogue',type=Path,default=ROOT/'runtime/researchbridge.db')
    parser.add_argument('--entities',type=Path,default=ROOT/'data/academic_contact_entities.json')
    args=parser.parse_args()
    report=import_archive(args.db,args.sources,args.archive)
    if args.catalogue.exists() and args.entities.exists():
        report['catalogue_links']=link_catalogue_contacts(args.db,args.catalogue,args.entities)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
