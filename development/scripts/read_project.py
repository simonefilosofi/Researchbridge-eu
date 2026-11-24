"""Read a project's complete stored objective and attributed participation records."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent.parent
try:
    from .evidence_paths import CATALOGUE as DEFAULT_DB
except ImportError:
    from evidence_paths import CATALOGUE as DEFAULT_DB


def read_project(project_id, db_path=DEFAULT_DB):
    path = Path(db_path).resolve()
    if not path.is_file():
        raise FileNotFoundError('Database not found. Run python3 scripts/build_database.py first.')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute('SELECT * FROM projects WHERE project_id=?', (project_id,)).fetchone()
        if row is None:
            raise ValueError(f'Unknown project ID: {project_id}')
        project = dict(row)
        objective = project.pop('objective')
        evidence = []
        if objective:
            evidence.append({'id': f'project:{project_id}:objective', 'text': objective,
                             'source_url': project['source_url'], 'source_updated_at': project['updated_at'],
                             'type': 'funded_project_objective',
                             'interpretation': 'Describes stated aims/plans; not independent proof of achieved results or external access.'})
        participants = [dict(r) for r in conn.execute('''
            SELECT DISTINCT organisation_id,name,country,activity_type,role,ended,ror_id_candidate
            FROM participations WHERE project_id=? ORDER BY country,name''', (project_id,))]
        built = conn.execute("SELECT value FROM metadata WHERE key='built_at'").fetchone()[0]
    return {'project': project, 'evidence': evidence, 'participants': participants,
            'database_built_at': built, 'source_checked_live': False,
            'notice': 'Project participation does not attribute each capability or dataset to every partner. '
                      'Researcher identity, current activity, resource access and willingness need separate evidence. '
                      'ROR matches remain unverified candidates.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project_id')
    parser.add_argument('--db', type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    try:
        print(json.dumps(read_project(args.project_id, args.db), ensure_ascii=False, indent=2))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f'Read failed: {error}\n')


if __name__ == '__main__':
    main()
