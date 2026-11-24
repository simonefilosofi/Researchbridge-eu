"""Local run history and immutable outreach versions; mock submission only."""
from contextlib import contextmanager
import datetime as dt
import json
from pathlib import Path
import re
import sqlite3
import uuid
try:
    from .verify_proposal import digest, verification_is_current, validate_packet
except ImportError:
    from verify_proposal import digest, verification_is_current, validate_packet

ROOT=Path(__file__).resolve().parent.parent
DEFAULT_DB=ROOT/'runtime/application.db'


def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def encode(value):return json.dumps(value,ensure_ascii=False,sort_keys=True)


def validate_message(recipient,subject,body):
    if not all(isinstance(v,str) for v in (recipient,subject,body)):raise ValueError('Message fields must be strings.')
    if len(recipient)>254 or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}",recipient):
        raise ValueError('Recipient must be one bare email address; display names and multiple recipients are not supported.')
    local,domain=recipient.rsplit('@',1)
    if len(local)>64 or local.startswith('.') or local.endswith('.') or '..' in local or any(not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',label) for label in domain.split('.')):
        raise ValueError('Invalid email local part or domain label.')
    if not 1<=len(subject)<=180 or not subject.strip() or any(ord(c)<32 or ord(c)==127 for c in subject):raise ValueError('Subject must be 1-180 characters without control characters.')
    if not 1<=len(body)<=8000 or not body.strip() or any((ord(c)<32 and c not in '\r\n\t') or ord(c)==127 for c in body):raise ValueError('Body must be 1-8000 characters without unsafe control characters.')
    return {'recipient':recipient,'subject':subject,'body':body}


def message_hash(recipient,subject,body):
    return digest(validate_message(recipient,subject,body))


def context_hash(packet,verification):
    review={k:verification.get(k) for k in ('status','packet_hash','source_hashes','checks','prompt_hash','model')}
    return digest({'packet':packet,'verification':review})


class ApplicationStore:
    def __init__(self,path=DEFAULT_DB):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connection() as c:
            if c.execute('PRAGMA user_version').fetchone()[0] not in (0,1):raise ValueError('Unsupported application database version.')
            c.executescript('''
            CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,kind TEXT,parent_id TEXT,status TEXT,input_json TEXT,output_json TEXT,error TEXT,created_at TEXT,updated_at TEXT);
            CREATE TABLE IF NOT EXISTS selections(id TEXT PRIMARY KEY,run_id TEXT REFERENCES runs(id),role TEXT,proposal_index INTEGER,packet_json TEXT,verification_json TEXT,context_hash TEXT,updated_at TEXT,UNIQUE(run_id,role,proposal_index));
            CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,selection_id TEXT REFERENCES selections(id),recipient TEXT,latest_version INTEGER,created_at TEXT,UNIQUE(selection_id,recipient));
            CREATE TABLE IF NOT EXISTS message_versions(message_id TEXT REFERENCES messages(id),version INTEGER,recipient TEXT,subject TEXT,body TEXT,content_hash TEXT,context_hash TEXT,metadata_json TEXT,state TEXT,approved_hash TEXT,operation_id TEXT UNIQUE,provider_reference TEXT,error TEXT,created_at TEXT,updated_at TEXT,PRIMARY KEY(message_id,version));
            CREATE TABLE IF NOT EXISTS mock_submissions(operation_id TEXT PRIMARY KEY,message_id TEXT,version INTEGER,snapshot_json TEXT,outcome TEXT,created_at TEXT);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,entity_id TEXT,event TEXT,payload_json TEXT,created_at TEXT);
            PRAGMA user_version=1;
            ''')

    @contextmanager
    def connection(self,write=False):
        c=sqlite3.connect(self.path,timeout=10,isolation_level=None);c.row_factory=sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        try:
            if write:c.execute('BEGIN IMMEDIATE')
            yield c
            if write:c.commit()
        except BaseException:
            if write:c.rollback()
            raise
        finally:c.close()

    @staticmethod
    def event(c,entity,event,payload=None):
        c.execute('INSERT INTO events(entity_id,event,payload_json,created_at) VALUES(?,?,?,?)',(entity,event,encode(payload or {}),now()))

    def begin_run(self,kind,input_data,parent_id=None):
        rid='run-'+uuid.uuid4().hex
        with self.connection(True) as c:
            c.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?)',(rid,kind,parent_id,'running',encode(input_data),None,None,now(),now()))
        return rid

    def finish_run(self,rid,status,output=None,error=None):
        with self.connection(True) as c:
            c.execute('UPDATE runs SET status=?,output_json=?,error=?,updated_at=? WHERE id=? AND status=?',
                      (status,encode(output) if output is not None else None,error,now(),rid,'running'))

    def execute_run(self,kind,input_data,callback,parent_id=None):
        rid=self.begin_run(kind,input_data,parent_id)
        try:
            output=callback();self.finish_run(rid,output.get('status','completed'),output)
            return rid,output
        except Exception as error:
            self.finish_run(rid,'failed',error=str(error));raise
        except BaseException:
            self.finish_run(rid,'interrupted',error='Execution interrupted.');raise

    def import_run(self,output):
        rid='import-'+digest(output)[:24]
        with self.connection(True) as c:
            c.execute('INSERT OR IGNORE INTO runs VALUES(?,?,?,?,?,?,?,?,?)',
                (rid,'imported_coordination',None,output.get('status','completed'),encode({}),encode(output),None,now(),now()))
        return rid

    def select(self,run_id,role,index,packet,verification):
        validate_packet(packet)
        verification=verification or {}  # Persist changed context even while its new review is pending.
        key='selection-'+digest({'run':run_id,'role':role,'index':index})[:24];binding=context_hash(packet,verification)
        with self.connection(True) as c:
            old=c.execute('SELECT * FROM selections WHERE id=?',(key,)).fetchone()
            if old and old['context_hash']!=binding:
                inflight=c.execute("SELECT 1 FROM messages m JOIN message_versions v ON v.message_id=m.id AND v.version=m.latest_version WHERE m.selection_id=? AND v.state='SUBMITTING'",(key,)).fetchone()
                if inflight:raise ValueError('Cannot replace proposal context while submission is in progress.')
                c.execute("UPDATE message_versions SET state='DRAFT',approved_hash=NULL,updated_at=? WHERE state='REVIEWED' AND message_id IN (SELECT id FROM messages WHERE selection_id=?)",(now(),key))
                self.event(c,key,'context_changed',{'previous_hash':old['context_hash'],'current_hash':binding})
            c.execute('INSERT INTO selections VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET packet_json=excluded.packet_json,verification_json=excluded.verification_json,context_hash=excluded.context_hash,updated_at=excluded.updated_at',
                (key,run_id,role,index,encode(packet),encode(verification),binding,now()))
        return key

    def update_selection(self,selection_id,packet,verification=None):
        with self.connection() as c:old=self.selection_row(c,selection_id)
        return self.select(old['run_id'],old['role'],old['proposal_index'],packet,verification)

    def get_selection(self,selection_id):
        with self.connection() as c:return self.selection_row(c,selection_id)

    @staticmethod
    def selection_row(c,selection_id):
        row=c.execute('SELECT * FROM selections WHERE id=?',(selection_id,)).fetchone()
        if row is None:raise ValueError('Unknown selected proposal.')
        return dict(row)

    @staticmethod
    def assert_context(selection,binding=None):
        if binding is not None and binding!=selection['context_hash']:raise ValueError('Draft uses an older proposal/profile/review; create a new draft version from the current context.')
        packet=json.loads(selection['packet_json']);review=json.loads(selection['verification_json'])
        if not verification_is_current(review,packet):raise ValueError('Proposal verification or retained sources have changed; reverify before approval/submission.')
        return packet,review

    @staticmethod
    def version_row(c,message_id,version=None):
        head=c.execute('SELECT * FROM messages WHERE id=?',(message_id,)).fetchone()
        if head is None:raise ValueError('Unknown message.')
        version=head['latest_version'] if version is None else version
        row=c.execute('SELECT * FROM message_versions WHERE message_id=? AND version=?',(message_id,version)).fetchone()
        if row is None:raise ValueError('Unknown message version.')
        return dict(head),dict(row)

    def find_message(self,selection_id,recipient):
        with self.connection() as c:
            row=c.execute('SELECT id FROM messages WHERE selection_id=? AND recipient=?',(selection_id,recipient)).fetchone()
        return self.view_message(row['id']) if row else None

    def create_message(self,selection_id,recipient,subject,body,metadata=None,expected_context=None):
        content=validate_message(recipient,subject,body);mid='message-'+uuid.uuid4().hex
        with self.connection(True) as c:
            selected=self.selection_row(c,selection_id);self.assert_context(selected,expected_context)
            pending=c.execute("SELECT 1 FROM messages m JOIN message_versions v ON v.message_id=m.id AND v.version=m.latest_version WHERE m.selection_id=? AND v.state IN ('SUBMITTING','UNKNOWN')",(selection_id,)).fetchone()
            if pending:raise ValueError('An existing submission for this selection is in progress or uncertain; resolve it first.')
            existing=c.execute('SELECT id FROM messages WHERE selection_id=? AND recipient=?',(selection_id,recipient)).fetchone()
            if existing:mid=existing['id']
            else:
                c.execute('INSERT INTO messages VALUES(?,?,?,?,?)',(mid,selection_id,recipient,1,now()))
                self.insert_version(c,mid,1,content,selected['context_hash'],metadata)
                self.event(c,mid,'draft_created',{'version':1})
        return self.view_message(mid)

    @staticmethod
    def insert_version(c,mid,version,content,binding,metadata=None):
        c.execute('INSERT INTO message_versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (mid,version,content['recipient'],content['subject'],content['body'],digest(content),binding,encode(metadata or {}),'DRAFT',None,None,None,None,now(),now()))

    def edit_message(self,mid,version,recipient,subject,body):
        content=validate_message(recipient,subject,body)
        with self.connection(True) as c:
            head,old=self.version_row(c,mid,version)
            if version!=head['latest_version']:raise ValueError('Stale edit; reload the latest version.')
            if old['state'] in ('SUBMITTING','ACCEPTED','UNKNOWN'):raise ValueError('Cannot edit an in-progress, accepted or uncertain operation.')
            selected=self.selection_row(c,head['selection_id']);self.assert_context(selected)
            c.execute('UPDATE messages SET recipient=?,latest_version=? WHERE id=?',(recipient,version+1,mid))
            metadata={'edited_from_version':version}
            previous=json.loads(old['metadata_json'])
            if previous.get('contact'):
                metadata['contact']=previous['contact']
                metadata['contact_matches_recipient']=previous['contact']['address_or_url']==recipient
                metadata['contact_provenance_notice']='Retained original suggestion; recipient edits are user-supplied and require fresh message approval.'
            self.insert_version(c,mid,version+1,content,selected['context_hash'],metadata)
            self.event(c,mid,'draft_edited',{'old_version':version,'new_version':version+1})
        return self.view_message(mid)

    def approve_message(self,mid,version,expected_hash,reviewed=False):
        if reviewed is not True:raise ValueError('Explicit confirmation that the exact message was reviewed is required.')
        with self.connection(True) as c:
            head,row=self.version_row(c,mid,version)
            if message_hash(row['recipient'],row['subject'],row['body'])!=row['content_hash']:raise ValueError('Saved message content no longer matches its hash.')
            if version!=head['latest_version'] or expected_hash!=row['content_hash']:raise ValueError('Approval refers to a stale version or different content.')
            if row['state'] not in ('DRAFT','REVIEWED'):raise ValueError('This message cannot be approved; failed submissions require a new version.')
            self.assert_context(self.selection_row(c,head['selection_id']),row['context_hash'])
            c.execute("UPDATE message_versions SET state='REVIEWED',approved_hash=?,updated_at=? WHERE message_id=? AND version=?",(expected_hash,now(),mid,version))
            self.event(c,mid,'message_reviewed',{'version':version,'content_hash':expected_hash})
        return self.view_message(mid)

    def mock_provider(self,snapshot,outcome='accepted'):
        with self.connection(True) as c:
            c.execute('INSERT OR IGNORE INTO mock_submissions VALUES(?,?,?,?,?,?)',
                (snapshot['operation_id'],snapshot['message_id'],snapshot['version'],encode(snapshot),outcome,now()))
            receipt=c.execute('SELECT * FROM mock_submissions WHERE operation_id=?',(snapshot['operation_id'],)).fetchone()
            if json.loads(receipt['snapshot_json'])!=snapshot:raise ValueError('Operation ID was reused with different content.')
        if receipt['outcome']=='timeout':raise TimeoutError('Mock acknowledgement timeout; acceptance is uncertain.')
        return {'outcome':receipt['outcome'],'provider_reference':'mock-'+snapshot['operation_id'],'simulated':True}

    def submit_message(self,mid,version,expected_hash,outcome='accepted',provider=None):
        if outcome not in ('accepted','rejected','timeout'):raise ValueError('Unknown mock outcome.')
        with self.connection(True) as c:
            head,row=self.version_row(c,mid,version)
            if message_hash(row['recipient'],row['subject'],row['body'])!=row['content_hash']:raise ValueError('Saved message content no longer matches its hash.')
            if version!=head['latest_version'] or expected_hash!=row['content_hash']:raise ValueError('Submission refers to a stale version or different content.')
            if row['operation_id'] is not None:return dict(row,simulation=True,duplicate_or_existing=True)
            if row['state']!='REVIEWED' or row['approved_hash']!=row['content_hash']:raise ValueError('Review and approve this exact message before submission.')
            self.assert_context(self.selection_row(c,head['selection_id']),row['context_hash'])
            operation=uuid.uuid4().hex
            c.execute("UPDATE message_versions SET state='SUBMITTING',operation_id=?,updated_at=? WHERE message_id=? AND version=?",(operation,now(),mid,version))
            snapshot={'operation_id':operation,'message_id':mid,'version':version,'recipient':row['recipient'],
                      'subject':row['subject'],'body':row['body'],'content_hash':row['content_hash'],'simulation':True}
            self.event(c,mid,'mock_submission_claimed',{'version':version,'operation_id':operation})
        # Claim is committed before the provider call; pass only the saved snapshot.
        try:
            receipt=(provider or (lambda s:self.mock_provider(s,outcome)))(snapshot)
            if receipt.get('outcome') not in ('accepted','rejected'):raise RuntimeError('Provider outcome is uncertain.')
            state='ACCEPTED' if receipt['outcome']=='accepted' else 'FAILED'
            reference=receipt.get('provider_reference');error=None if state=='ACCEPTED' else 'Mock provider rejected submission.'
        except Exception as problem:state='UNKNOWN';reference=None;error=str(problem)
        with self.connection(True) as c:
            c.execute("UPDATE message_versions SET state=?,provider_reference=?,error=?,updated_at=? WHERE message_id=? AND version=? AND state='SUBMITTING' AND operation_id=?",(state,reference,error,now(),mid,version,operation))
            self.event(c,mid,'mock_submission_result',{'version':version,'operation_id':operation,'reported_state':state})
        return self.view_message(mid)

    def resolve_unknown(self,mid,version,resolution,checked=False):
        if checked is not True or resolution not in ('accepted','failed'):raise ValueError('Explicit provider-record check and accepted/failed resolution required.')
        with self.connection(True) as c:
            head,row=self.version_row(c,mid,version)
            if version!=head['latest_version'] or row['state']!='UNKNOWN':raise ValueError('Only the current uncertain operation can be resolved.')
            c.execute('UPDATE message_versions SET state=?,updated_at=? WHERE message_id=? AND version=?',(resolution.upper(),now(),mid,version))
            self.event(c,mid,'uncertain_operation_resolved',{'version':version,'resolution':resolution,'origin':'explicit_user_report'})
        return self.view_message(mid)

    def recover(self):
        with self.connection(True) as c:
            runs=c.execute("UPDATE runs SET status='interrupted',error='Recovered unfinished run; restart only by user action.',updated_at=? WHERE status='running'",(now(),)).rowcount
            rows=c.execute("SELECT message_id,version FROM message_versions WHERE state='SUBMITTING'").fetchall()
            c.execute("UPDATE message_versions SET state='UNKNOWN',error='Interrupted submission; check provider records before any new attempt.',updated_at=? WHERE state='SUBMITTING'",(now(),))
            for r in rows:self.event(c,r['message_id'],'submission_recovered_unknown',{'version':r['version']})
        return {'interrupted_runs':runs,'uncertain_submissions':len(rows),'simulation':True}

    def view_message(self,mid):
        with self.connection() as c:
            head,row=self.version_row(c,mid);selected=self.selection_row(c,head['selection_id'])
            versions=[dict(v) for v in c.execute('SELECT version,state,content_hash,operation_id,created_at FROM message_versions WHERE message_id=? ORDER BY version',(mid,))]
        try:self.assert_context(selected,row['context_hash']);current=True
        except ValueError:current=False
        intact=message_hash(row['recipient'],row['subject'],row['body'])==row['content_hash']
        provenance=json.loads(row['metadata_json']).get('contact')
        origin='published_official_page_user_confirmed' if provenance and provenance['address_or_url']==row['recipient'] else 'user_supplied_unverified'
        return dict(row,selection_id=head['selection_id'],context_current=current,content_integrity=intact,versions=versions,simulation=True,
                    recipient_origin=origin,delivery_status='not_attempted_simulation')

    def history(self):
        with self.connection() as c:
            return {'runs':[dict(r) for r in c.execute('SELECT * FROM runs ORDER BY created_at')],
                    'messages':[dict(r) for r in c.execute('SELECT * FROM messages ORDER BY created_at')],
                    'versions':[dict(r) for r in c.execute('SELECT * FROM message_versions ORDER BY created_at')],
                    'mock_submissions':[dict(r) for r in c.execute('SELECT * FROM mock_submissions ORDER BY created_at')],
                    'events':[dict(r) for r in c.execute('SELECT * FROM events ORDER BY id')], 'simulation':True}
