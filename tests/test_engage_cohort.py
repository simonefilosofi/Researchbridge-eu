"""Explicit institution selection must not confuse names or revive ended projects."""
import sqlite3
import unittest
from scripts.prepare_expanded_corpus import include_institutions


class EngageCohortTests(unittest.TestCase):
    def registry(self):
        return {'universities':[{'id':'example','name':'Example University','country':'DE','alliance_status':'partner_university',
            'cordis_entities':[{'organisation_id':'123','source_name':'EXAMPLE UNIVERSITY'}]}]}

    def database(self):
        db=sqlite3.connect(':memory:'); self.addCleanup(db.close); db.row_factory=sqlite3.Row
        db.execute('CREATE TABLE participations(project_id TEXT,organisation_id TEXT,name TEXT,country TEXT,activity_type TEXT,ended TEXT)')
        db.executemany('INSERT INTO participations VALUES(?,?,?,?,?,?)',[
            ('current','123','EXAMPLE UNIVERSITY','DE','HES','false'),
            ('ended-participation','123','EXAMPLE UNIVERSITY','DE','HES','true'),
            ('historical-project','123','EXAMPLE UNIVERSITY','DE','HES','false'),
            ('wrong-entity','456','EXAMPLE UNIVERSITY OF APPLIED SCIENCES','DE','HES','false')])
        return db

    def test_only_exact_entity_with_eligible_project_and_active_participation_added(self):
        reasons={'base':['background']}
        coverage=include_institutions(reasons,{'current':{},'ended-participation':{},'wrong-entity':{}},self.database(),self.registry())
        self.assertEqual(set(reasons),{'base','current'})
        self.assertEqual(coverage[0]['catalogue_projects_all_dates'],3)
        self.assertEqual(coverage[0]['selected_project_ids'],['current'])
        self.assertEqual(reasons['current'],['institution_cohort:engage-eu:example'])

    def test_identity_conflict_fails_instead_of_silent_merge(self):
        for field,value in [('country','FR')]:
            registry=self.registry(); registry['universities'][0][field]=value
            with self.assertRaisesRegex(ValueError,'name/country'):
                include_institutions({}, {'current':{}},self.database(),registry)
        registry=self.registry();registry['universities'][0]['cordis_entities'][0]['source_name']='DIFFERENT UNIVERSITY'
        with self.assertRaisesRegex(ValueError,'name/country'):
            include_institutions({}, {'current':{}},self.database(),registry)

    def test_no_eligible_project_is_reported_as_gap(self):
        reasons={}
        coverage=include_institutions(reasons,{},self.database(),self.registry())
        self.assertEqual(reasons,{})
        self.assertEqual(coverage[0]['coverage_status'],'no_eligible_project_in_retained_catalogue')
