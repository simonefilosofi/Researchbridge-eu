"""Run labelled development retrieval cases; no model, tuning or network access."""
import argparse
import datetime as dt
import json
from pathlib import Path
import time

# Direct script invocation places this directory on sys.path.
from read_project import read_project
from search_projects import search_projects

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases', type=Path, default=ROOT / 'data/evaluation/development_cases.json')
    parser.add_argument('--db', type=Path, default=ROOT / 'runtime/researchbridge.db')
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/retrieval_development.json')
    args = parser.parse_args()
    specification = json.loads(args.cases.read_text())
    results = []
    for case in specification['cases']:
        if case['kind'] == 'clarification':
            results.append({'case_id': case['id'], 'status': 'not_implemented',
                            'reason': 'A lexical search function does not decide when to clarify. Requires the future grounded agent.'})
            continue
        started = time.monotonic()
        response = search_projects(case['query'], args.db, as_of=specification['as_of'], limit=5)
        ids = [r['project_id'] for r in response['results']]
        expected = case['expected_candidate_ids']
        ranks = {i: ids.index(i) + 1 if i in ids else None for i in expected}
        evidence = {i: read_project(i, args.db) for i in ids}
        source_ids = {p['id'] for record in evidence.values() for p in record['evidence']}
        sources_found = all(i in source_ids for i in case['expected_source_ids'])
        distractors = [i for i in case['known_distractor_ids'] if i in ids]
        results.append({'case_id': case['id'], 'query': case['query'], 'returned_ids': ids,
                        'expected_candidate_ranks': ranks,
                        'expected_candidate_hit_at_5': any(i in ids for i in expected),
                        'expected_source_ids_readable': sources_found,
                        'known_distractors_retrieved': distractors,
                        'seconds': round(time.monotonic() - started, 4),
                        'review_status': 'Known false positive present' if distractors else 'Candidate hit only; full relevance assessment pending',
                        'retrieved_evidence': list(evidence.values()),
                        'grounded_answer_behaviour': 'not_implemented'})
    report = {'created_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'as_of': specification['as_of'],
              'case_provenance': specification['purpose'],
              'notice': 'Development diagnostics, not an overall task-success score. A candidate hit does not establish precision, useful complementarity or validated access.',
              'cases': results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'report': str(args.output), 'cases': [
        {k: v for k, v in r.items() if k != 'retrieved_evidence'} for r in results]}, indent=2))


if __name__ == '__main__':
    main()
