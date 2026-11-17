"""Bounded contact extraction from registered official pages; never sends messages."""
import argparse
import datetime as dt
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sqlite3
import urllib.parse
import urllib.request

try:
    from .application_store import ApplicationStore, DEFAULT_DB, now, encode, validate_message
    from .verify_proposal import digest
except ImportError:
    from application_store import ApplicationStore, DEFAULT_DB, now, encode, validate_message
    from verify_proposal import digest

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / 'data/contact_sources.json'
MAX_BYTES = 1_000_000
EMAIL = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}")


class Page(HTMLParser):
    """Read visible text and mail links without executing page code or following links."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.emails = []
        self.hidden = 0
        self.has_form = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'style', 'noscript', 'template'):
            self.hidden += 1
        if self.hidden:
            return
        if tag == 'form':
            self.has_form = True
        href = attrs.get('href', '') if tag == 'a' else attrs.get('ds-href', '') if tag == 'ds-link' else ''
        if href.lower().startswith('mailto:'):
            address = urllib.parse.unquote(href[7:].split('?', 1)[0])
            try:
                validate_message(address, 'Contact', 'Contact')
            except ValueError:
                return
            self.emails.append(address)
            self.parts.append(address)

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript', 'template') and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.parts.append(' '.join(data.split()))


def official_url(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError('Registered contact pages require a normal HTTPS URL.')
    if not re.fullmatch(r'[A-Za-z0-9.-]+\.[A-Za-z]{2,63}', parsed.hostname):
        raise ValueError('Contact source must use a registered public domain.')
    return parsed


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Contact page redirected; inspect and update its registered URL explicitly.')


def fetch_page(source):
    # Only administrator-curated registry entries reach this function. No model/user URL tool.
    official_url(source['url'])
    request = urllib.request.Request(source['url'], headers={'User-Agent': 'ResearchBridgeEU-CoursePrototype/1.0'})
    with urllib.request.build_opener(NoRedirects).open(request, timeout=15) as response:
        if response.headers.get_content_type() != 'text/html':
            raise ValueError('Contact extraction currently supports HTML only.')
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Contact page exceeds the one-megabyte limit.')
        return raw.decode(response.headers.get_content_charset() or 'utf-8', errors='replace')


def extract(source, html):
    if len(html.encode()) > MAX_BYTES:
        raise ValueError('Contact page exceeds the one-megabyte limit.')
    page = Page()
    page.feed(html)
    text = ' '.join(page.parts)
    if len(text) < 25:
        raise ValueError('Insufficient readable page content; dynamic/protected page may require manual inspection.')
    candidates = sorted(set(page.emails + EMAIL.findall(text)))
    records = []
    for address in candidates[:50]:
        try:
            validate_message(address, 'Contact', 'Contact')
        except ValueError:
            continue
        if address.lower().split('@')[0] in ('firstname.lastname', 'first.last', 'name', 'email', 'example', 'your.email'):
            continue  # Published naming templates are not a named person's address.
        annotation = source.get('annotations', {}).get(address, {})
        # Labels are curated, not guessed from an email local part. Recheck supporting words.
        if annotation and not all(word.casefold() in text.casefold() for word in annotation['required_text']):
            annotation = {}
        index = text.find(address)
        excerpt = text[max(0, index - 120):index + len(address) + 180]
        records.append({'contact_type': 'email', 'address_or_url': address,
            'person_or_team': annotation.get('person_or_team'), 'role': annotation.get('role'),
            'route_type': annotation.get('route_type', 'unspecified'),
            'purposes': annotation.get('purposes', source['purposes']),
            'priority': annotation.get('priority', 50),
            'reason': annotation.get('reason', 'Published address; role and relevance require user inspection.'),
            'source_excerpt': excerpt, 'label_origin': 'curated_and_text_checked' if annotation else 'unknown'})
    # An official contact page is useful even when its email is hidden or absent.
    records.append({'contact_type': 'form' if page.has_form and source.get('form_route') else 'contact_page',
        'address_or_url': source['url'], 'person_or_team': source['label'], 'role': None,
        'route_type': source.get('route_type', 'general'), 'purposes': source['purposes'], 'priority': 100,
        'reason': 'Open the official contact page; no automatic form submission or email inference.',
        'source_excerpt': text[:220], 'label_origin': 'curated_source_registry'})
    return records, text


class ContactBook:
    def __init__(self, store, registry=SOURCES):
        self.store = store
        data = json.loads(Path(registry).read_text())
        self.sources = {s['id']: s for s in data['sources']}
        if len(self.sources) != len(data['sources']):
            raise ValueError('Duplicate contact source IDs.')
        for source in self.sources.values():
            official_url(source['url'])
        with store.connection(True) as c:
            c.executescript('''
                CREATE TABLE IF NOT EXISTS contact_checks(
                    id INTEGER PRIMARY KEY, source_id TEXT, checked_at TEXT,
                    status TEXT, origin TEXT, source_hash TEXT, error TEXT);
                CREATE TABLE IF NOT EXISTS contacts(
                    id TEXT PRIMARY KEY, source_id TEXT, entity_id TEXT,
                    source_hash TEXT, record_json TEXT, retrieved_at TEXT);
            ''')

    def discover(self, entity_id, fetcher=None, origin='live'):
        if origin not in ('live', 'replay'):
            raise ValueError('Unknown contact retrieval origin.')
        selected = [s for s in self.sources.values() if s['entity_id'] == entity_id]
        if len(selected) > 3:
            raise ValueError('Prototype contact discovery is limited to three registered pages per entity.')
        checks = []
        for source in selected:
            checked = now()
            try:
                html = (fetcher or fetch_page)(source)
                records, text = extract(source, html)
                content_hash = digest({'url': source['url'], 'html': html})
                with self.store.connection(True) as c:
                    for record in records:
                        record.update(entity_id=entity_id, entity_kind=source['entity_kind'],
                            country=source['country'], source_id=source['id'], source_url=source['url'],
                            source_hash=content_hash, retrieved_at=checked)
                        contact_id = 'contact-' + digest(record)[:24]
                        record['id'] = contact_id
                        c.execute('INSERT OR IGNORE INTO contacts VALUES(?,?,?,?,?,?)',
                            (contact_id, source['id'], entity_id, content_hash, encode(record), checked))
                    c.execute('INSERT INTO contact_checks(source_id,checked_at,status,origin,source_hash) VALUES(?,?,?,?,?)',
                        (source['id'], checked, 'checked', origin, content_hash))
                checks.append({'source_id': source['id'], 'status': 'checked', 'origin': origin,
                    'routes': len(records), 'email_routes': sum(r['contact_type'] == 'email' for r in records)})
            except (ValueError, OSError, RuntimeError) as error:
                with self.store.connection(True) as c:
                    c.execute('INSERT INTO contact_checks(source_id,checked_at,status,origin,error) VALUES(?,?,?,?,?)',
                        (source['id'], checked, 'failed', origin, str(error)))
                checks.append({'source_id': source['id'], 'status': 'failed', 'error': str(error)})
        return {'entity_id': entity_id, 'status': 'checked' if selected and all(c['status']=='checked' for c in checks)
                else 'partial' if any(c['status']=='checked' for c in checks) else 'unavailable',
            'checks': checks, 'suggestions': self.suggest(entity_id),
            'notice': 'Bounded registered official-page extraction, not a general web search. No contact implies no address was established.'}

    def suggest(self, entity_id, purpose=None):
        suggestions = []
        with self.store.connection() as c:
            for source in self.sources.values():
                if source['entity_id'] != entity_id:
                    continue
                latest = c.execute('SELECT * FROM contact_checks WHERE source_id=? ORDER BY id DESC LIMIT 1', (source['id'],)).fetchone()
                success = c.execute("SELECT * FROM contact_checks WHERE source_id=? AND status='checked' ORDER BY id DESC LIMIT 1", (source['id'],)).fetchone()
                if not success:
                    continue
                rows = c.execute('SELECT record_json FROM contacts WHERE source_id=? AND source_hash=? AND retrieved_at=?',
                    (source['id'], success['source_hash'], success['checked_at'])).fetchall()
                for row in rows:
                    record = json.loads(row['record_json'])
                    if not record['purposes'] or (purpose and purpose not in record['purposes']):
                        continue
                    age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(success['checked_at'])
                    record.update(last_checked_at=latest['checked_at'], last_success_at=success['checked_at'],
                        check_status='failed' if latest['status']=='failed' else 'stale' if age.days>=30 else 'observed',
                        retrieval_origin=success['origin'], needs_recheck=latest['status']=='failed' or age.days>=30 or success['origin']=='replay',
                        deliverability='unverified', recipient_confirmation_required=True)
                    suggestions.append(record)
        return sorted(suggestions, key=lambda r: (r['priority'], r['source_id'], r['address_or_url']))

    def confirm(self, contact_id, recipient, confirmed=False):
        if confirmed is not True:
            raise ValueError('Review and explicitly confirm the suggested recipient before drafting.')
        with self.store.connection() as c:
            row = c.execute('SELECT * FROM contacts WHERE id=?', (contact_id,)).fetchone()
        if row is None:
            raise ValueError('Unknown contact suggestion.')
        current = next((r for r in self.suggest(row['entity_id']) if r['id']==contact_id), None)
        if not current:
            raise ValueError('Contact suggestion was superseded; reload and confirm the current route.')
        if current['contact_type'] != 'email':
            raise ValueError('This is a page/form route, not an email. Open its official link and copy a reviewed draft manually.')
        if current['address_or_url'] != recipient:
            raise ValueError('Recipient does not match the confirmed suggestion. Use manual recipient entry for a correction.')
        return dict(current, confirmed_by='explicit_caller_action',
            notice='Published contact evidence only; user must judge relevance. No deliverability or stakeholder interest established.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=DEFAULT_DB)
    parser.add_argument('--sources', type=Path, default=SOURCES, help='Trusted local registry; never supplied by model output.')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('sources')
    discover = commands.add_parser('discover')
    discover.add_argument('--entity', required=True)
    suggest = commands.add_parser('suggest')
    suggest.add_argument('--entity', required=True)
    suggest.add_argument('--purpose', choices=('academic', 'market_feedback', 'investment'))
    args = parser.parse_args()
    try:
        book = ContactBook(ApplicationStore(args.db), args.sources)
        if args.command=='sources': result=list(book.sources.values())
        elif args.command=='discover': result=book.discover(args.entity)
        else: result=book.suggest(args.entity,args.purpose)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError, OSError, RuntimeError, sqlite3.Error) as error:
        parser.exit(1,'Contact discovery failed: '+str(error)+'\n')


if __name__ == '__main__':
    main()
