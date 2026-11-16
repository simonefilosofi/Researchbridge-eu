"""Refresh feasibility experiment: real snapshots, isolated temporary SQLite DB.

No production database, model API, scheduler or email is touched. Synthetic changes
and failures exercise update/rollback mechanics only, not upstream release changes.
"""
from pathlib import Path
from contextlib import closing
import datetime
import gzip
import hashlib
import json
import sqlite3
import tempfile
import time

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / 'data' / 'processed'
REPORT = BASE / 'reports' / 'refresh_feasibility' / 'local_results.json'

def load(name):
    with gzip.open(DATA / name, 'rt', encoding='utf-8') as f:
        return [json.loads(line) for line in f]

def prepare(rows, id_key):
    result = []
    for row in rows:
        if not row.get(id_key):
            raise ValueError('Missing stable ID')
        if id_key == 'project_id':
            datetime.datetime.fromisoformat(row['updated_at'])
        text = json.dumps(row, sort_keys=True, ensure_ascii=False)
        result.append((row[id_key], text, hashlib.sha256(text.encode()).hexdigest()))
    if len({r[0] for r in result}) != len(result):
        raise ValueError('Duplicate stable IDs in snapshot')
    return result

def apply(conn, entities, projects, success_marker, fail_after_upsert=False):
    # Parse/validate before publication; one transaction publishes all rows/state.
    entities = prepare(entities, 'ror_id')
    projects = prepare(projects, 'project_id')
    with conn:
        for table, records in [('institutions', entities), ('projects', projects)]:
            conn.executemany(
                f'INSERT INTO {table}(id,payload,content_hash) VALUES(?,?,?) '
                'ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,content_hash=excluded.content_hash '
                f'WHERE {table}.content_hash != excluded.content_hash', records)
        if fail_after_upsert:
            raise RuntimeError('Synthetic interruption before publication')
        conn.execute('INSERT INTO state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', ('last_success', success_marker))

def digest(conn):
    h = hashlib.sha256()
    for table in ['institutions', 'projects', 'state']:
        for row in conn.execute(f'SELECT * FROM {table} ORDER BY 1'):
            h.update(json.dumps(row, ensure_ascii=False).encode())
    return h.hexdigest()

started = time.monotonic()
entities = load('europe_education_institutions.jsonl.gz')
projects = []
for programme in ['horizon_europe', 'horizon_2020', 'fp7']:
    projects.extend(load(programme + '_projects.jsonl.gz'))
with tempfile.TemporaryDirectory(prefix='researchbridge-refresh-probe-') as tmp:
    path = Path(tmp) / 'probe.db'
    with closing(sqlite3.connect(path)) as conn:
        for table in ['institutions', 'projects']:
            conn.execute(f'CREATE TABLE {table}(id TEXT PRIMARY KEY,payload TEXT NOT NULL,content_hash TEXT NOT NULL)')
        conn.execute('CREATE TABLE state(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
        conn.commit()
        phases = {}
        before = time.monotonic()
        apply(conn, entities, projects, 'first-success')
        phases['initial_load_seconds'] = round(time.monotonic() - before, 3)
        before_hash = digest(conn)
        change_counter = conn.total_changes
        before = time.monotonic()
        apply(conn, entities, projects, 'first-success')
        phases['unchanged_replay_seconds'] = round(time.monotonic() - before, 3)
        assert digest(conn) == before_hash
        # The success marker is written; row contents and entity counts stay equal.
        replay_changes = conn.total_changes - change_counter
        changed = dict(projects[0]); changed['title'] += ' [SYNTHETIC REFRESH TEST]'
        before = time.monotonic()
        change_counter = conn.total_changes
        apply(conn, [], [changed], 'second-success')
        assert json.loads(conn.execute('SELECT payload FROM projects WHERE id=?', (changed['project_id'],)).fetchone()[0])['title'] == changed['title']
        phases['single_changed_record_seconds'] = round(time.monotonic() - before, 3)
        changes_for_one_record = conn.total_changes - change_counter
        stable_hash = digest(conn)
        bad = dict(projects[1]); bad['updated_at'] = 'invalid-date'
        try:
            apply(conn, [], [bad], 'must-not-publish')
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid record accepted')
        assert digest(conn) == stable_hash
        interrupted = dict(projects[1]); interrupted['title'] += ' [SYNTHETIC ROLLBACK TEST]'
        try:
            apply(conn, [], [interrupted], 'must-not-publish', fail_after_upsert=True)
        except RuntimeError:
            pass
        else:
            raise AssertionError('Interruption did not fail')
        assert digest(conn) == stable_hash
        counts = {t: conn.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ['institutions', 'projects']}
        assert counts == {'institutions':len(entities), 'projects':len(projects)}
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        report = {
            'status': 'passed', 'environment': 'local isolated temporary SQLite database',
            'real_input_counts': counts, 'timings': phases,
            'unchanged_replay_keeps_same_payloads_and_counts': True,
            'unchanged_replay_sql_changes_including_success_marker': replay_changes,
            'synthetic_single_change_sql_changes_including_success_marker': changes_for_one_record,
            'synthetic_changed_record_applied': True,
            'invalid_record_preserves_data_and_last_success': True,
            'synthetic_interruption_rolls_back_upsert_and_last_success': True,
            'sqlite_integrity': 'ok', 'database_bytes': path.stat().st_size,
            'not_tested': ['A future real source release', 'Production snapshot switching', 'Deleted/merged records and changed participation relations', 'Embedding/search-index refresh', 'OS scheduling or hosted operation', 'OpenAIRE API ingestion', 'Real-world accuracy of upstream information'],
        }
report['elapsed_seconds'] = round(time.monotonic()-started, 3)
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
