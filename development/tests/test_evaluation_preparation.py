"""Split integrity, protected reference labels and privacy of the evidence freeze."""
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from scripts import prepare_evaluation as prep


class EvaluationPreparationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.suite=self.root/'suite';self.suite.mkdir()
        for name in prep.SPEC_FILES:shutil.copy2(prep.SUITE/name,self.suite/name)

    def test_declared_splits_and_run_counts_agree(self):
        self.assertEqual(prep.validate_specs(self.suite),{'development':10,'holdout':6,'workflow':5})

    def test_duplicate_prompt_across_splits_is_rejected(self):
        dev=prep.read_json(self.suite/prep.SPEC_FILES[1]);path=self.suite/prep.SPEC_FILES[2];hold=prep.read_json(path)
        hold['cases'][0]['request']='  '+dev['cases'][0]['request'].upper()+'  '
        path.write_text(json.dumps(hold))
        with self.assertRaises(ValueError):prep.validate_specs(self.suite)

    def test_reference_answers_are_excluded_from_model_input(self):
        case=prep.read_json(self.suite/prep.SPEC_FILES[1])['cases'][0]
        data=prep.model_input(case,'2026-11-17')
        self.assertEqual(set(data),{'request','as_of'})
        self.assertNotIn('expected_route',data);self.assertNotIn('reference_project_ids',data)

    def test_contact_freeze_copies_no_private_application_tables_or_unregistered_contacts(self):
        source=self.root/'application.db';target=self.root/'contacts.db';registry=self.root/'sources.json'
        registry.write_text(json.dumps({'sources':[{'id':'public'}]}))
        with closing(sqlite3.connect(source)) as db, db:
            db.execute('CREATE TABLE contacts(id TEXT,source_id TEXT,entity_id TEXT,source_hash TEXT,record_json TEXT,retrieved_at TEXT)')
            db.execute('CREATE TABLE contact_checks(id INTEGER,source_id TEXT,checked_at TEXT,status TEXT,origin TEXT,source_hash TEXT,error TEXT)')
            db.execute('CREATE TABLE runs(private_input TEXT)');db.execute('INSERT INTO runs VALUES(?)',('Private unpublished research',))
            db.executemany('INSERT INTO contacts VALUES(?,?,?,?,?,?)', [('a','public','entity','hash','{}','date'),('b','unregistered','other','hash','{}','date')])
            db.execute('INSERT INTO contact_checks VALUES(?,?,?,?,?,?,?)',(1,'public','date','checked','replay','hash',None))
        result=prep.snapshot_contacts(source,target,registry);self.assertEqual(result['routes_retained'],1)
        with closing(sqlite3.connect(target)) as db:
            self.assertEqual({r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")},{'contacts','contact_checks'})
            self.assertEqual(db.execute('SELECT id FROM contacts').fetchall(),[('a',)])
        with self.assertRaises(ValueError):prep.snapshot_contacts(source,target,registry)

    def test_changed_frozen_artifact_is_detected(self):
        artifact=self.root/'evidence.txt';artifact.write_text('Frozen evidence')
        manifest=self.suite/'evaluation_freeze_manifest.json'
        manifest.write_text(json.dumps({'assets':[{'path':'evidence.txt','sha256':prep.file_hash(artifact)}],'source_code':[],'execution_gate_pending':['A0 implementation']}))
        with patch.object(prep,'ROOT',self.root):
            self.assertTrue(prep.check_freeze(manifest)['fingerprints_match'])
            data=prep.read_json(manifest);data['models']={'generation':'frozen-generation','embedding':'frozen-embedding'}
            manifest.write_text(json.dumps(data))
            with patch.object(prep,'load_environment',return_value={'generation_model':'other','embedding_model':'frozen-embedding'}):
                with self.assertRaises(ValueError):prep.check_freeze(manifest)
            artifact.write_text('Changed evidence')
            with self.assertRaises(ValueError):prep.check_freeze(manifest)

    def test_existing_manifest_cannot_be_overwritten(self):
        output=self.root/'manifest.json';output.write_text('{}')
        with self.assertRaises(ValueError):prep.create_freeze(output,self.root/'contacts.db',self.suite)
        self.assertEqual(output.read_text(),'{}')


if __name__=='__main__':unittest.main()
