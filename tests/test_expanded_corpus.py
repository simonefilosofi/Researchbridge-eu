"""Expansion isolation and source preservation checks, not relevance evaluation."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from scripts.prepare_expanded_corpus import prepare, ROOT


class ExpandedCorpusTests(unittest.TestCase):
    def test_eligibility_exact_passages_and_repeatable_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/'catalogue.db'; config=root/'sectors.json'
            with sqlite3.connect(source) as db:
                db.executescript('CREATE TABLE projects(project_id TEXT,title TEXT,acronym TEXT,objective TEXT,source_url TEXT,updated_at TEXT,start_date TEXT,end_date TEXT,status TEXT); CREATE TABLE participations(project_id TEXT,name TEXT,country TEXT,role TEXT,ended TEXT,activity_type TEXT);')
                for i in range(25):
                    db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?,?,?,?)',(str(i),'Battery research','B','  Battery storage  '+ ' '.join('word'+str(j) for j in range(300)),'https://cordis.europa.eu/project/id/'+str(i),'2026-01-01','2025-01-01','2028-01-01','SIGNED'))
                    db.execute('INSERT INTO participations VALUES(?,?,?,?,?,?)',(str(i),'University '+str(i),'IT' if i%2 else 'DE','participant','false','HES'))
                db.execute("UPDATE projects SET end_date='2025-01-01' WHERE project_id='0'")
                db.execute("UPDATE projects SET status='CLOSED' WHERE project_id='1'")
                db.execute("UPDATE participations SET ended='true' WHERE project_id='2'")
                db.execute("UPDATE participations SET activity_type='PRC' WHERE project_id='3'")
            config.write_text(json.dumps({'as_of':'2026-11-18','target_projects':20,'seed':11,'theme_quota':10,'sectors':[{'id':'battery','selection_terms':['battery storage']}]}))
            before=hashlib.sha256(source.read_bytes()).hexdigest()
            first=prepare(source,root/'first.db',root/'first.json',config)
            second=prepare(source,root/'second.db',root/'second.json',config)
            self.assertEqual(first['corpus_fingerprint'],second['corpus_fingerprint'])
            self.assertEqual(before,hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(first['projects'],20)
            with sqlite3.connect(source) as original, sqlite3.connect(root/'first.db') as output:
                objectives=dict(original.execute('SELECT project_id,objective FROM projects'))
                for identifier,text,left,right,digest in output.execute('SELECT project_id,text,char_start,char_end,content_hash FROM passages'):
                    self.assertNotIn(identifier,{'0','1','2','3'})
                    self.assertEqual(text,objectives[identifier][left:right])
                    self.assertEqual(digest,hashlib.sha256(text.encode()).hexdigest())
                self.assertGreater(output.execute("SELECT count(*) FROM passage_search WHERE passage_search MATCH 'battery'").fetchone()[0],0)

    def test_baseline_output_is_rejected_before_any_write(self):
        for target in ('researchbridge.db','rag_pilot.db','rag_embeddings.db'):
            with self.assertRaisesRegex(ValueError,'baseline'):
                prepare('/absent/source.db',ROOT/'runtime'/target,'/absent/manifest.json','/absent/config.json')

    def test_source_cannot_be_its_own_output(self):
        with self.assertRaisesRegex(ValueError,'baseline'):
            prepare('/tmp/source.db','/tmp/source.db','/absent/manifest.json','/absent/config.json')
