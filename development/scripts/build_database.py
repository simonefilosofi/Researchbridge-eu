"""Build an atomic, local SQLite/FTS5 catalogue from prepared source inventories."""
import argparse
import datetime as dt
import gzip
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
PROGRAMMES = ('horizon_europe', 'horizon_2020', 'fp7')
DEFAULT_DB = ROOT / 'runtime' / 'researchbridge.db'


def records(path):
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            yield json.loads(line)


def build_database(data_dir=ROOT / 'data' / 'processed', db_path=DEFAULT_DB):
    data_dir, db_path = Path(data_dir), Path(db_path)
    inputs = [data_dir / 'europe_education_institutions.jsonl.gz']
    for programme in PROGRAMMES:
        inputs.extend(data_dir / (programme + suffix) for suffix in
                      ('_projects.jsonl.gz', '_europe_participations.jsonl.gz'))
    for path in inputs:
        if not path.is_file():
            raise FileNotFoundError(f'Missing {path}. Prepare the source inventories first.')
    db_path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix='.catalogue-', suffix='.db', dir=db_path.parent)
    os.close(handle)
    conn = None
    started = time.monotonic()
    try:
        conn = sqlite3.connect(temporary)
        conn.execute('PRAGMA foreign_keys=ON')
        conn.executescript('''
            CREATE TABLE institutions(ror_id TEXT PRIMARY KEY, name TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE projects(
                project_id TEXT UNIQUE NOT NULL, programme TEXT NOT NULL,
                title TEXT NOT NULL, acronym TEXT, objective TEXT, keywords TEXT,
                start_date TEXT, end_date TEXT, status TEXT, updated_at TEXT, source_url TEXT);
            CREATE TABLE participations(
                project_id TEXT NOT NULL REFERENCES projects(project_id), organisation_id TEXT,
                name TEXT NOT NULL, country TEXT, activity_type TEXT, role TEXT,
                ended TEXT, ror_id_candidate TEXT);
            CREATE INDEX participation_project ON participations(project_id);
            CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE VIRTUAL TABLE project_search USING fts5(
                title, acronym, objective, keywords, content='projects', content_rowid='rowid',
                tokenize='unicode61 remove_diacritics 2');
        ''')
        with conn:
            conn.executemany('INSERT INTO institutions VALUES(?,?,?)', (
                (r['ror_id'], r['name'], json.dumps(r, ensure_ascii=False)) for r in records(inputs[0])))
            for programme in PROGRAMMES:
                def project_rows():
                    for r in records(data_dir / (programme + '_projects.jsonl.gz')):
                        dt.datetime.fromisoformat(r['updated_at'])
                        for key in ('start_date', 'end_date'):
                            if r.get(key):
                                dt.date.fromisoformat(r[key])
                        yield (r['project_id'], programme, r['title'], r.get('acronym') or '',
                               r.get('objective') or '', r.get('keywords') or '', r.get('start_date'),
                               r.get('end_date'), r.get('reported_status'), r['updated_at'], r['source_url'])
                conn.executemany('INSERT INTO projects VALUES(?,?,?,?,?,?,?,?,?,?,?)', project_rows())
                conn.executemany('INSERT INTO participations VALUES(?,?,?,?,?,?,?,?)', (
                    (r['project_id'], r.get('organisation_id'), r['name'], r['country'],
                     r.get('activity_type'), r.get('role'), r.get('end_of_participation'),
                     r.get('ror_id_candidate'))
                    for r in records(data_dir / (programme + '_europe_participations.jsonl.gz'))))
            conn.execute("INSERT INTO project_search(project_search) VALUES('rebuild')")
            info = {'schema_version': '1', 'built_at': dt.datetime.now(dt.timezone.utc).isoformat(),
                    'source_files': json.dumps([p.name for p in inputs]),
                    'notice': 'Historical and scheduled research; availability is not verified. ROR name matches are candidates.'}
            conn.executemany('INSERT INTO metadata VALUES(?,?)', info.items())
        if conn.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('A participation references an absent project')
        if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Database integrity check failed')
        counts = {t: conn.execute(f'SELECT count(*) FROM {t}').fetchone()[0]
                  for t in ('institutions', 'projects', 'participations')}
        conn.close()
        conn = None
        os.replace(temporary, db_path)
        return dict(database=str(db_path), counts=counts,
                    build_seconds=round(time.monotonic() - started, 3), bytes=db_path.stat().st_size)
    finally:
        if conn is not None:
            conn.close()
        for path in (temporary, temporary + '-journal'):
            Path(path).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data' / 'processed')
    parser.add_argument('--db', type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    try:
        print(json.dumps(build_database(args.data_dir, args.db), indent=2))
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        parser.exit(1, f'Build failed; previous database preserved: {error}\n')


if __name__ == '__main__':
    main()
