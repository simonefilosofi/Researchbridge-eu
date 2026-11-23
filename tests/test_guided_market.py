import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts import guided_market as m,expand_market_corpus as c
from scripts.guided_discovery import GuidedDiscoveryPortal

class GuidedMarketTests(unittest.TestCase):
    def entity(self,mid='company:1',country='DE',kind='engineering_consultancy'):
        return {'market_id':mid,'display_name':'Acme Engineering','country':country,'entity_type':kind,'description':'Acme provides thermodynamic system simulation and industrial energy process engineering services.','description_source_id':'about','description_source_url':'https://acme.eu/about','source_ids':['about','contact'],'evidence_level':'automatically_source_checked_description','identity_note':'Automatic identity check; current interest unconfirmed.','review_gaps':['Interest and exact remit unconfirmed.'],'contacts':[{'kind':'email','value':'info@acme.eu','source_id':'contact','purpose':'General enquiry','scope':'General routing; not a verified specialist.'}],'project_links':[]}
    def root(self,folder):
        root=Path(folder);data=root/'data/market';data.mkdir(parents=True)
        rows=[self.entity(),self.entity('company:2','IT'),self.entity('fund:1','NL','investor_commercialisation')]
        rows[2]['description']='Acme invests in early-stage clean energy research commercialisation.'
        c.write_gzip(data/'expanded_matching_entities.jsonl.gz',rows);c.write_gzip(data/'expanded_matching_sources.jsonl.gz',[{'id':'about','url':'https://acme.eu/about','observed_at':'2026-11-18'},{'id':'contact','url':'https://acme.eu/contact','observed_at':'2026-11-18'}]);m.build(root);return root,rows
    def intent(self):return {'clarify':False,'question':'','research_summary':'Industrial thermal modelling','capability_need':'Thermodynamic simulation advice','countries':['DE'],'excluded_countries':[],'queries':['thermodynamic industrial energy simulation'],'purpose':'validation','unsafe_outreach_requested':False}
    def test_country_and_investor_filters_apply_before_ranking(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=self.root(folder);intent=self.intent()
            self.assertEqual([x['entity']['market_id'] for x in m.search(intent,root,False)],['company:1'])
            intent.update(countries=[],excluded_countries=['DE'],purpose='funding',queries=['clean energy investment'])
            self.assertEqual([x['entity']['market_id'] for x in m.search(intent,root,False)],['fund:1'])
    def test_unusable_descriptions_remain_excluded(self):
        r=self.entity();r['description']='Yhteystiedot Tietosuojaseloste Rekisterinpitäjä privacy notice and account controller information.'
        self.assertFalse(m.useful_description(r));self.assertTrue(c.recommendation_eligible(r))
    def test_explicit_only_constraint_overrides_wrong_model_country(self):
        response=self.intent();response['countries']=['IT']
        with patch.object(m.api,'structured_response',return_value=(response,{},'test')):
            intent=m.plan('Germany only: industrial process simulation advice.','validation')
        self.assertEqual(intent['countries'],['DE'])
    def test_forged_or_consortium_quote_cannot_publish(self):
        r=self.entity();candidate={'entity':r,'source_records':{}}
        proposal={'id':r['market_id'],'decision':'accept','strength':2,'quote':'Our consortium owns a fully operational pilot plant.','contribution':'Plant access'}
        with patch.object(m.api,'structured_response',return_value=({'decisions':{r['market_id']:{k:v for k,v in proposal.items() if k!='id'}},'primary_id':r['market_id']}, {},'test')) as provider:
            matches,trace=m.assess(self.intent(),[candidate],verify=False)
        self.assertEqual(matches,[]);self.assertEqual(provider.call_count,1)
    def test_independent_verifier_can_reject_selector(self):
        r=self.entity();candidate={'entity':r,'source_records':{}};proposal={'id':r['market_id'],'decision':'accept','strength':2,'quote':r['description'],'contribution':'Simulation discussion'}
        responses=[({'decisions':{r['market_id']:{k:v for k,v in proposal.items() if k!='id'}},'primary_id':r['market_id']}, {},'test'),({'checks':{r['market_id']:{'accept':False,'reason':'Specific requirement is not supported.','quote':'','contribution':''}},'best_id':''},{},'test')]
        with patch.object(m.api,'structured_response',side_effect=responses):matches,trace=m.assess(self.intent(),[candidate])
        self.assertEqual(matches,[]);self.assertFalse(trace['verification'][r['market_id']]['accept'])
    def test_repeated_or_missing_candidate_decisions_fail_closed(self):
        r=self.entity();d={'id':r['market_id'],'decision':'reject','strength':0,'quote':'','contribution':''}
        with patch.object(m.api,'structured_response',return_value=({'decisions':{},'primary_id':''}, {},'test')):
            with self.assertRaises(ValueError):m.assess(self.intent(),[{'entity':r}])
    def test_clarification_skips_search_and_preserves_question(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=self.root(folder);p=GuidedDiscoveryPortal(root,root/'state');intent=self.intent();intent.update(clarify=True,question='What research result and practical contribution should we focus on?')
            with patch.object(m,'plan',return_value=intent),patch.object(m,'search') as search,patch('scripts.guided_discovery.api.load_environment',return_value={'key_configured':True}):
                prepared=p.prepare({'abstract':'I need collaborators but have not chosen a research result.','mode':'live'})
            search.assert_not_called();run=p.finish(prepared,[],{});self.assertEqual(run['status'],'clarification');self.assertIn('?',run['question'])
    def test_email_uses_sourced_quote_and_recipient_without_auto_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=self.root(folder);p=GuidedDiscoveryPortal(root,root/'state');intent=self.intent();candidates=m.search(intent,root,False);prepared={'abstract':'We investigate industrial heat-cycle simulation.','mode':'local','purpose':'validation','intent':intent,'candidates':candidates}
            cards,trace=p.market_cards(prepared,assessment=False);run=p.finish(prepared,cards,trace);draft=p.draft({'discovery_id':run['id'],'match_id':cards[0]['id'],'sender':'Demo Researcher','mode':'template'})
            self.assertEqual(draft['recipient'],'info@acme.eu');self.assertIn(rows[0]['description'],draft['body']);self.assertNotIn('approved',draft)

    def test_project_summary_writer_cannot_mix_in_company_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=self.root(folder);p=GuidedDiscoveryPortal(root,root/'state');intent=self.intent()
            prepared={'abstract':'We investigate industrial heat-cycle simulation.','mode':'local','purpose':'validation','intent':intent,'candidates':m.search(intent,root,False)}
            cards,trace=p.market_cards(prepared,assessment=False);run=p.finish(prepared,cards,trace)
            with patch.object(m.api,'structured_response',return_value=({'research_summary':'We investigate industrial heat-cycle simulation.'},{},m.MATCHER)) as writer:
                draft=p.draft({'discovery_id':run['id'],'match_id':cards[0]['id'],'sender':'Demo Researcher','mode':'model'})
            payload=json.loads(writer.call_args.args[0][1]['content'])
            self.assertEqual(payload,{'research':prepared['abstract']})
            self.assertIn(rows[0]['description'],draft['body']);self.assertEqual(draft['recipient'],'info@acme.eu')
            self.assertIn('What information would your team need',draft['body'])

    def test_academic_findings_are_not_reported_as_overall_market_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=self.root(folder);p=GuidedDiscoveryPortal(root,root/'state')
            prepared={'abstract':'Industrial simulation collaboration.','mode':'local','purpose':'collaboration','intent':self.intent(),'candidates':[]}
            with patch.object(p,'academic_cards',return_value=[{'id':'academic:1','kind':'academic'}]):
                run=p.finish(prepared,[],{},include_academic=True)
            self.assertEqual(run['status'],'findings');self.assertEqual(run['component_status']['market'],'no_supported_market_match')
            self.assertEqual(run['component_status']['academic'],'findings');self.assertIn('No supported market introduction',run['notice'])

    def test_missing_academic_email_cannot_leave_an_invented_contact_next_step(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows=self.root(folder);p=GuidedDiscoveryPortal(root,root/'state')
            passage={'project_id':'1','title':'Heat-pump instrumentation','text':'Research on heat-pump temperature measurement.','start_date':'2020-01-01','end_date':'2030-01-01','source_url':'https://cordis.europa.eu/project/id/1','source_updated_at':'2026-11-01','participants':[{'name':'Example University','country':'DE','role':'coordinator'}]}
            def assessor(cards,*args,**kwargs):
                cards[0]['next_step']='Reach out to the project contact';return cards
            with patch('scripts.guided_discovery.rag_pilot.retrieve',return_value={'passages':[passage]}),patch.object(p,'_academic_contacts',return_value=([],{})),patch.object(p,'assess_pool',side_effect=assessor):
                cards=p.academic_cards({'intent':self.intent(),'abstract':'Heat-pump research collaboration.','mode':'live','purpose':'collaboration'})
            self.assertFalse(cards[0]['email']);self.assertTrue(cards[0]['next_step'].startswith('No published email'))

    def test_case_repair_returns_literal_source_but_never_rewrites_claim(self):
        self.assertEqual(m.exact_quote('ACME provides engineering.', 'Acme provides engineering.'), 'Acme provides engineering.')
        self.assertEqual(m.exact_quote('Acme owns a pilot facility.', 'Acme provides engineering.'), '')
    def test_portable_cache_restores_embeddings_without_query_history(self):
        import sqlite3
        from scripts import guided_market_cache as cache
        with tempfile.TemporaryDirectory() as folder:
            root,rows=self.root(folder)
            with sqlite3.connect(m.dbpath(root)) as db:
                for (text,) in db.execute('SELECT text FROM entities').fetchall():
                    db.execute('INSERT OR REPLACE INTO vectors VALUES(?,?,?)',(m.vector_key(text),cache.MODEL,m.pack([0.0]*1536)))
                db.execute('INSERT INTO queries VALUES(?,?,?)',('private-query',cache.MODEL,m.pack([0.0]*1536)))
            cache.export(root);m.dbpath(root).unlink();self.assertTrue(cache.restore(root));self.assertFalse(cache.restore(root))
            with sqlite3.connect(m.dbpath(root)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM queries').fetchone()[0],0)
                self.assertEqual(db.execute('SELECT count(*) FROM entities').fetchone()[0],3)
            m.dbpath(root).unlink();(root/cache.ARCHIVE).write_bytes(b'corrupt')
            with self.assertRaises(ValueError):cache.restore(root)
            self.assertFalse(m.dbpath(root).exists())

if __name__=='__main__':unittest.main()
