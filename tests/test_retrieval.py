"""Deterministic retrieval/atomic-publication checks using small synthetic source fixtures."""
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.build_database import build_database, PROGRAMMES
from scripts.search_projects import search_projects
from scripts.read_project import read_project


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.db = self.root / 'catalogue.db'
        self.data = self.root / 'processed'
        self.data.mkdir()
        def project(identifier, end='2028-01-01'):
            return dict(project_id=identifier, title='Clinical imaging ' + identifier,
                        acronym=identifier, objective='Clinical imaging validation needs patient datasets.',
                        keywords='clinical imaging', start_date='2024-01-01', end_date=end,
                        reported_status='SIGNED', updated_at='2026-10-01 00:00:00',
                        source_url='https://example.org/projects/' + identifier)
        self.rows = [project('P1'), project('P2', '2025-01-01'), project('P3'), project('P4')]
        self.write('europe_education_institutions.jsonl.gz', [dict(ror_id='example-ror', name='Example University')])
        for programme in PROGRAMMES:
            self.write(programme + '_projects.jsonl.gz', self.rows if programme == PROGRAMMES[0] else [])
            participants = []
            if programme == PROGRAMMES[0]:
                for i, country, kind, ended in [('P1','IT','HES','false'),('P2','GB','HES','false'),
                                                ('P3','IT','PRC','false'),('P4','BG','HES','true')]:
                    participants.append(dict(project_id=i, organisation_id='ORG-' + i,
                                             name='Example University' if kind == 'HES' else 'Example Company',
                                             country=country, activity_type=kind, role='participant',
                                             end_of_participation=ended, ror_id_candidate=None))
                participants.append(dict(participants[0]))  # Preserve raw duplication, collapse output.
            self.write(programme + '_europe_participations.jsonl.gz', participants)
        build_database(self.data, self.db)

    def tearDown(self):
        self.temporary.cleanup()

    def write(self, filename, rows):
        with gzip.open(self.data / filename, 'wt', encoding='utf-8') as f:
            for row in rows:
                f.write(json.dumps(row) + '\n')

    def search(self, query='clinical imaging', **kwargs):
        return search_projects(query, self.db, as_of='2026-11-16', **kwargs)['results']

    def test_current_academic_filter_and_provenance(self):
        results = self.search()
        self.assertEqual([r['project_id'] for r in results], ['P1'])
        self.assertEqual(results[0]['source_url'], 'https://example.org/projects/P1')
        self.assertIn('Clinical', results[0]['evidence_excerpt'])
        self.assertEqual(len(results[0]['academic_participants']), 1)
        self.assertEqual(results[0]['availability'], 'unverified')

    def test_historical_country_and_no_evidence(self):
        self.assertEqual({r['project_id'] for r in self.search(status='all')}, {'P1','P2','P4'})
        self.assertEqual(self.search(country='GB'), [])
        self.assertEqual([r['project_id'] for r in self.search(country='GB', status='all')], ['P2'])
        self.assertEqual(self.search('unfindablecapabilityxyz'), [])

    def test_query_input_is_literal_and_read_only(self):
        before = hashlib.sha256(self.db.read_bytes()).digest()
        self.search('clinical" OR *')
        self.assertEqual(hashlib.sha256(self.db.read_bytes()).digest(), before)
        with self.assertRaises(ValueError):
            self.search('the and research')

    def test_read_full_objective_with_attributed_evidence(self):
        result = read_project('P1', self.db)
        self.assertEqual(result['evidence'][0]['id'], 'project:P1:objective')
        self.assertEqual(result['evidence'][0]['text'], self.rows[0]['objective'])
        self.assertEqual(result['evidence'][0]['source_url'], self.rows[0]['source_url'])
        self.assertFalse(result['source_checked_live'])
        self.assertTrue(result['participants'])

    def test_read_unknown_or_injected_id_fails_without_changing_database(self):
        before = hashlib.sha256(self.db.read_bytes()).digest()
        for project_id in ['missing', "P1' OR 1=1 --"]:
            with self.assertRaises(ValueError):
                read_project(project_id, self.db)
        self.assertEqual(hashlib.sha256(self.db.read_bytes()).digest(), before)

    def test_failed_rebuild_keeps_previous_database(self):
        before = hashlib.sha256(self.db.read_bytes()).digest()
        self.rows[0]['updated_at'] = 'not-a-date'
        self.write(PROGRAMMES[0] + '_projects.jsonl.gz', self.rows)
        with self.assertRaises(ValueError):
            build_database(self.data, self.db)
        self.assertEqual(hashlib.sha256(self.db.read_bytes()).digest(), before)
        self.assertEqual([r['project_id'] for r in self.search()], ['P1'])


if __name__ == '__main__':
    unittest.main()
