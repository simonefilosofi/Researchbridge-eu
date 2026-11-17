"""Exact-message approval, persistence, concurrency and uncertain submission controls."""
import copy
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from scripts.application_store import ApplicationStore, message_hash, validate_message
from scripts.verify_proposal import VerificationSources, digest
from scripts.outreach import create_outreach_draft, generate_email

REF='arbonaut_inventory_existing_solution_1'


def fixture():
    proposal={'application_hypothesis':'Explore improved forest inventory.',
        'potential_user_hypothesis':'Forest operators may find this useful.',
        'potential_buyer_hypothesis':'A forestry business might pay.',
        'next_validation_step':'Ask about current inventory workflows.',
        'evidence':{'solution':[{'id':REF}]}}
    run={'status':'completed','intake':{'scientific_task':'Forest inventory research','academic_need':'','industry_goal':'Explore practical use'},
         'specialists':{'industry':{'findings':{'opportunities':[proposal]}}}}
    from scripts.verify_proposal import packet_from_run
    packet=packet_from_run(run,'industry')
    review={'status':'completed','packet_hash':digest(packet),'proposal_version':1,'profile_version':1,
        'source_hashes':{REF:digest(VerificationSources([REF]).canonical(REF))},
        'checks':[{'claim_id':c['id'],'claim_text':c['text'],'claim_kind':c['kind'],'status':'unverified',
                   'evidence_ids':[REF],'reason':'Exploratory hypothesis.','remaining_checks':['Ask stakeholders.']} for c in packet['claims']],
        'prompt_hash':'unit-test','model':'unit-test','outreach_authorised':False}
    return run,packet,review


class OutreachTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=ApplicationStore(Path(self.tmp.name)/'application.db')
        self.run,self.packet,self.review=fixture()
        self.rid=self.store.import_run(self.run)
        self.sid=self.store.select(self.rid,'industry',0,self.packet,self.review)
        self.draft=self.store.create_message(self.sid,'researcher@example.org','Exploratory discussion','Hello,\nCould we discuss current workflows?\nDemo Researcher')

    def approve(self,draft=None):
        d=draft or self.draft
        return self.store.approve_message(d['message_id'],d['version'],d['content_hash'],reviewed=True)

    def send(self,draft=None,**kwargs):
        d=draft or self.draft
        return self.store.submit_message(d['message_id'],d['version'],d['content_hash'],**kwargs)

    def edit(self,draft=None):
        d=draft or self.draft
        return self.store.edit_message(d['message_id'],d['version'],'other@example.org','Updated invitation','Hello,\nWould a brief research discussion be useful?')

    def test_generation_never_implies_review(self):
        with self.assertRaises(ValueError):self.send()
        with self.assertRaises(ValueError):self.store.approve_message(self.draft['message_id'],1,self.draft['content_hash'])
        self.assertEqual(self.store.history()['mock_submissions'],[])

    def test_edit_preserves_old_content_and_clears_approval(self):
        self.approve();edited=self.edit()
        self.assertEqual(edited['state'],'DRAFT');self.assertIsNone(edited['approved_hash'])
        self.assertNotEqual(edited['content_hash'],self.draft['content_hash'])
        with self.assertRaises(ValueError):self.send()
        with self.assertRaises(ValueError):self.send(edited)
        versions=self.store.history()['versions'];self.assertEqual(len(versions),2)
        self.assertEqual(versions[0]['body'],self.draft['body'])
        self.approve(edited);self.assertEqual(self.send(edited)['state'],'ACCEPTED')

    def test_hash_covers_recipient_subject_body_exactly(self):
        old=message_hash('a@example.org','Subject','Body')
        for fields in [('b@example.org','Subject','Body'),('a@example.org','Subject ','Body'),('a@example.org','Subject','Body\n')]:
            self.assertNotEqual(old,message_hash(*fields))
        with self.assertRaises(ValueError):self.store.approve_message(self.draft['message_id'],1,'wrong',True)

    def test_header_injection_and_multiple_recipients_rejected(self):
        for recipient in ['a@example.org\r\nBcc: b@example.org','a@example.org,b@example.org','Person <a@example.org>','.a@example.org','a@bad..org']:
            with self.assertRaises(ValueError):validate_message(recipient,'Subject','Body')
        with self.assertRaises(ValueError):validate_message('a@example.org','Subject\nInjected','Body')

    def test_content_corruption_blocks_approval_and_submission(self):
        self.approve()
        with self.store.connection(True) as c:c.execute('UPDATE message_versions SET body=?',('Changed after approval',))
        with self.assertRaises(ValueError):self.send()
        with self.assertRaises(ValueError):self.approve()

    def test_changed_profile_pending_review_revokes_approval(self):
        self.approve();changed=copy.deepcopy(self.packet);changed['profile_version']=2
        self.store.update_selection(self.sid,changed)
        viewed=self.store.view_message(self.draft['message_id'])
        self.assertFalse(viewed['context_current']);self.assertEqual(viewed['state'],'DRAFT')
        self.assertIsNone(viewed['approved_hash'])
        with self.assertRaises(ValueError):self.approve()
        with self.assertRaises(ValueError):self.send()
        with self.assertRaises(ValueError):self.edit()
        review=dict(self.review,packet_hash=digest(changed),profile_version=2)
        self.store.update_selection(self.sid,changed,review)
        with self.assertRaises(ValueError):self.approve()
        fresh=self.edit();self.approve(fresh);self.assertEqual(self.send(fresh)['state'],'ACCEPTED')

    def test_changed_retained_source_blocks_approval_and_submission(self):
        self.approve()
        with patch('scripts.application_store.verification_is_current',return_value=False):
            with self.assertRaises(ValueError):self.approve()
            with self.assertRaises(ValueError):self.send()
        self.assertEqual(self.store.history()['mock_submissions'],[])

    def test_duplicate_click_reuses_all_terminal_operations(self):
        for outcome,state in [('accepted','ACCEPTED'),('rejected','FAILED'),('timeout','UNKNOWN')]:
            with self.subTest(outcome=outcome):
                tmp=ApplicationStore(Path(self.tmp.name)/(outcome+'.db'))
                rid=tmp.import_run(self.run);sid=tmp.select(rid,'industry',0,self.packet,self.review)
                d=tmp.create_message(sid,'researcher@example.org','Subject','Body')
                tmp.approve_message(d['message_id'],1,d['content_hash'],True)
                first=tmp.submit_message(d['message_id'],1,d['content_hash'],outcome)
                second=tmp.submit_message(d['message_id'],1,d['content_hash'],outcome)
                self.assertEqual(first['state'],state);self.assertEqual(second['state'],state)
                self.assertEqual(first['operation_id'],second['operation_id'])
                self.assertEqual(len(tmp.history()['mock_submissions']),1)
                self.assertTrue(first['simulation']);self.assertEqual(first['delivery_status'],'not_attempted_simulation')

    def test_concurrent_clicks_invoke_provider_once(self):
        self.approve();entered=threading.Event();release=threading.Event();results=[];errors=[];snapshots=[]
        def provider(snapshot):
            snapshots.append(snapshot);entered.set()
            if not release.wait(5):raise RuntimeError('Test provider wait expired.')
            return self.store.mock_provider(snapshot)
        def first():
            try:results.append(self.send(provider=provider))
            except BaseException as error:errors.append(error)
        thread=threading.Thread(target=first);thread.start()
        try:
            self.assertTrue(entered.wait(5))
            other=ApplicationStore(self.store.path)
            second=other.submit_message(self.draft['message_id'],1,self.draft['content_hash'],provider=provider)
            self.assertEqual(second['state'],'SUBMITTING')
            self.assertTrue(second['duplicate_or_existing'])
            with self.assertRaises(ValueError):self.store.update_selection(self.sid,dict(self.packet,profile_version=2))
        finally:release.set();thread.join(5)
        self.assertFalse(errors);self.assertEqual(len(snapshots),1)
        self.assertEqual(results[0]['state'],'ACCEPTED')
        self.assertEqual(len(self.store.history()['mock_submissions']),1)
        self.assertEqual(snapshots[0]['body'],self.draft['body'])

    def test_timeout_requires_explicit_resolution_and_new_reviewed_version(self):
        self.approve();unknown=self.send(outcome='timeout')
        with self.assertRaises(ValueError):self.edit()
        with self.assertRaises(ValueError):self.store.create_message(self.sid,'new@example.org','S','B')
        with self.assertRaises(ValueError):self.store.resolve_unknown(unknown['message_id'],1,'failed')
        self.store.resolve_unknown(unknown['message_id'],1,'failed',checked=True)
        self.assertEqual(self.send()['state'],'FAILED')
        edited=self.edit();self.approve(edited);self.assertEqual(self.send(edited)['state'],'ACCEPTED')
        self.assertEqual(len(self.store.history()['mock_submissions']),2)

    def test_process_crash_and_explicit_recovery_never_resend(self):
        self.approve();rid=self.store.begin_run('coordination',{})
        class Crash(BaseException):pass
        def provider(snapshot):raise Crash()
        with self.assertRaises(Crash):self.send(provider=provider)
        reopened=ApplicationStore(self.store.path)
        self.assertEqual(reopened.view_message(self.draft['message_id'])['state'],'SUBMITTING')
        self.assertEqual(reopened.recover(),{'interrupted_runs':1,'uncertain_submissions':1,'simulation':True})
        self.assertEqual(reopened.view_message(self.draft['message_id'])['state'],'UNKNOWN')
        with patch.object(reopened,'mock_provider') as called:
            reopened.submit_message(self.draft['message_id'],1,self.draft['content_hash']);called.assert_not_called()
        self.assertEqual(reopened.history()['runs'][1]['status'],'interrupted')

    def test_accepted_message_is_frozen(self):
        self.approve();self.send()
        with self.assertRaises(ValueError):self.edit()
        with self.assertRaises(ValueError):self.approve()

    def test_duplicate_draft_uses_existing_without_model_call(self):
        with patch('scripts.outreach.generate_email') as model:
            existing=create_outreach_draft(self.store,self.run,self.review,'industry',0,'researcher@example.org','Demo')
        model.assert_not_called();self.assertEqual(existing['message_id'],self.draft['message_id'])

    def test_failed_generation_is_persisted_without_new_message(self):
        with patch('scripts.outreach.generate_email',return_value={'status':'incomplete','error':'Provider failed'}):
            with self.assertRaises(RuntimeError):create_outreach_draft(self.store,self.run,self.review,'industry',0,'new@example.org','Demo')
        history=self.store.history();self.assertEqual(len(history['messages']),1)
        self.assertEqual(history['runs'][-1]['status'],'incomplete')
        self.assertIn('Provider failed',history['runs'][-1]['output_json'])

    def test_unverified_hypotheses_can_be_drafted_but_recipient_not_sent_to_model(self):
        with patch('scripts.outreach.structured_response',return_value=({'subject':'Discussion','body':'Hello, could this research help?\nDemo'},{},'test')) as model:
            d=create_outreach_draft(self.store,self.run,self.review,'industry',0,'private@example.org','Demo')
        self.assertEqual(d['state'],'DRAFT');self.assertIsNone(d['approved_hash'])
        self.assertNotIn('private@example.org',json.dumps(model.call_args.args[0]))
        self.assertEqual(d['recipient_origin'],'user_supplied_unverified')

    def test_stale_verification_prevents_generation(self):
        stale=dict(self.review,packet_hash='stale')
        with patch('scripts.outreach.structured_response') as model:
            result=generate_email(self.packet,stale,'Demo',model='test')
        model.assert_not_called();self.assertEqual(result['status'],'incomplete')

    def test_missing_source_binding_is_not_current_verification(self):
        from scripts.verify_proposal import verification_is_current
        self.assertFalse(verification_is_current(dict(self.review,source_hashes={}),self.packet))

    def test_context_changed_during_generation_cannot_attach_old_text_to_new_context(self):
        original=self.store.get_selection(self.sid)['context_hash']
        changed=copy.deepcopy(self.packet);changed['profile_version']=2
        review=dict(self.review,packet_hash=digest(changed),profile_version=2)
        self.store.update_selection(self.sid,changed,review)
        with self.assertRaises(ValueError):self.store.create_message(self.sid,'new@example.org','Subject','Old generation',expected_context=original)

    def test_run_failure_and_interrupt_are_saved(self):
        def failure():raise ValueError('Expected failure')
        with self.assertRaises(ValueError):self.store.execute_run('test',{},failure)
        def interruption():raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):self.store.execute_run('test',{},interruption)
        self.assertEqual([r['status'] for r in self.store.history()['runs'][-2:]],['failed','interrupted'])


if __name__=='__main__':unittest.main()
