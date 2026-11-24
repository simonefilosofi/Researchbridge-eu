"""Search the local project catalogue with BM25; no model or network required."""
import argparse
from contextlib import closing
import datetime as dt
import json
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parent.parent
try:
    from .evidence_paths import CATALOGUE as DEFAULT_DB
except ImportError:
    from evidence_paths import CATALOGUE as DEFAULT_DB
STOPWORDS = set('a an and are as at be by can find for from help i in is it me my of on or our project research that the this to want we with'.split())


def search_projects(query, db_path=DEFAULT_DB, limit=5, status='ongoing', country=None, as_of=None):
    if not 1 <= limit <= 20 or status not in ('ongoing', 'all'):
        raise ValueError('Limit must be 1–20 and status must be ongoing or all.')
    today = dt.date.fromisoformat(as_of) if as_of else dt.date.today()
    terms = list(dict.fromkeys(t for t in re.findall(r'\w+', query.casefold())
                               if len(t) > 1 and t not in STOPWORDS))
    if not terms:
        raise ValueError('Enter at least one specific research topic or capability.')
    if len(terms) > 32:
        raise ValueError('Use a focused query of at most 32 content terms.')
    country = country.upper() if country else None
    if country and not re.fullmatch('[A-Z]{2}', country):
        raise ValueError('Country must be a two-letter code, for example IT or GB.')
    db_path = Path(db_path).resolve()
    if not db_path.is_file():
        raise FileNotFoundError('Database not found. Run python3 scripts/build_database.py first.')
    # Quoted literal terms prevent user input from becoming FTS operators.
    match = ' OR '.join('"' + term + '"' for term in terms)
    conditions = ["h.project_id=p.project_id", "h.activity_type='HES'"]
    params = [match]
    if country:
        conditions.append('h.country=?')
        params.append(country)
    if status == 'ongoing':
        conditions.append("lower(coalesce(h.ended,'')) != 'true'")
    where = 'EXISTS(SELECT 1 FROM participations h WHERE ' + ' AND '.join(conditions) + ')'
    if status == 'ongoing':
        where += " AND p.start_date<=? AND p.end_date>=? AND p.status='SIGNED'"
        params.extend([today.isoformat(), today.isoformat()])
    params.append(limit)
    sql = '''SELECT p.*, bm25(project_search,3.0,5.0,1.0,2.0) AS bm25_score,
             snippet(project_search,2,'[',']',' … ',48) AS evidence_excerpt
             FROM project_search JOIN projects p ON p.rowid=project_search.rowid
             WHERE project_search MATCH ? AND ''' + where + '''
             ORDER BY bm25_score,p.project_id LIMIT ?'''
    with closing(sqlite3.connect(db_path.as_uri() + '?mode=ro', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        results = []
        for row in conn.execute(sql, params):
            result = dict(row)
            result.pop('objective')  # CLI output includes the bounded source excerpt instead.
            result['academic_participants'] = [dict(r) for r in conn.execute('''
                SELECT DISTINCT organisation_id,name,country,role,ended,ror_id_candidate
                FROM participations WHERE project_id=? AND activity_type='HES'
                ORDER BY country,name''', (row['project_id'],))]
            result['availability'] = 'unverified'
            result['ror_matches_verified'] = False
            results.append(result)
        built = conn.execute("SELECT value FROM metadata WHERE key='built_at'").fetchone()[0]
    return {'query': query, 'query_terms': terms, 'as_of': today.isoformat(), 'status_filter': status,
            'academic_participant_country': country, 'database_built_at': built, 'results': results,
            'notice': 'Lexical relevance is not collaboration fit. Brackets highlight query terms. '
                      'Ongoing means scheduled dates plus SIGNED status and a non-ended academic participation; '
                      'current activity, resource access and interest remain unverified. HES includes similar education bodies.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query')
    parser.add_argument('--db', type=Path, default=DEFAULT_DB)
    parser.add_argument('--limit', type=int, default=5)
    parser.add_argument('--status', choices=('ongoing', 'all'), default='ongoing')
    parser.add_argument('--country', help='Academic participant country (for example IT or GB)')
    parser.add_argument('--as-of', help='YYYY-MM-DD; defaults to the local current date')
    args = parser.parse_args()
    try:
        print(json.dumps(search_projects(args.query, args.db, args.limit, args.status,
                                         args.country, args.as_of), ensure_ascii=False, indent=2))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f'Search failed: {error}\n')


if __name__ == '__main__':
    main()
