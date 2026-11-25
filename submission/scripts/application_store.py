"""Local run history for the web application, plus email-field validation.

Nothing is sent from here: drafts are returned to the browser, where the user
reviews the exact recipient and message before opening their own email client.
"""
from contextlib import contextmanager
import datetime as dt
import json
from pathlib import Path
import re
import sqlite3
import uuid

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


class ApplicationStore:
    def __init__(self,path=DEFAULT_DB):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connection() as c:
            c.execute('CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,kind TEXT,parent_id TEXT,status TEXT,input_json TEXT,output_json TEXT,error TEXT,created_at TEXT,updated_at TEXT)')

    @contextmanager
    def connection(self,write=False):
        c=sqlite3.connect(self.path,timeout=10,isolation_level=None);c.row_factory=sqlite3.Row
        try:
            if write:c.execute('BEGIN IMMEDIATE')
            yield c
            if write:c.commit()
        except BaseException:
            if write:c.rollback()
            raise
        finally:c.close()

    def begin_run(self,kind,input_data,parent_id=None):
        rid='run-'+uuid.uuid4().hex
        with self.connection(True) as c:
            c.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?)',(rid,kind,parent_id,'running',encode(input_data),None,None,now(),now()))
        return rid

    def finish_run(self,rid,status,output=None,error=None):
        with self.connection(True) as c:
            c.execute('UPDATE runs SET status=?,output_json=?,error=?,updated_at=? WHERE id=? AND status=?',
                      (status,encode(output) if output is not None else None,error,now(),rid,'running'))

    def recover(self):
        """Mark runs left unfinished by a crash; they are never restarted automatically."""
        with self.connection(True) as c:
            runs=c.execute("UPDATE runs SET status='interrupted',error='Recovered unfinished run; restart only by user action.',updated_at=? WHERE status='running'",(now(),)).rowcount
        return {'interrupted_runs':runs}
