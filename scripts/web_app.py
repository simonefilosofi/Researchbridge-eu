"""Local HTML application over the existing research, verification and mock-outreach backend."""
import argparse
import mimetypes
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import threading
from urllib.parse import urlsplit
from unittest.mock import patch
try:
    from . import coordinator, verify_proposal, openai_client, outreach
    from .application_store import ApplicationStore, validate_message
    from .contacts import ContactBook
    from . import academic_contacts, expanded_runtime, discovery_portal, guided_discovery, prepare_release, revised_discovery, academic_matching
    from .evaluation_transport import PaidLedger
except ImportError:
    import coordinator, verify_proposal, openai_client, outreach
    from application_store import ApplicationStore, validate_message
    from contacts import ContactBook
    import academic_contacts, expanded_runtime, discovery_portal, guided_discovery, prepare_release, revised_discovery, academic_matching
    from evaluation_transport import PaidLedger
ROOT=Path(__file__).resolve().parent.parent
DEMO_CASES={'D01':'Interpretable paediatric imaging','D05':'Label-efficient forest inventory','D06':'Heat-pump sensing: research and industry','D10':'A topic outside the pilot'}


class WebApplication:
    def __init__(self,database=None,state=None,limit=.50,profile="baseline"):
        self.profile=profile
        if profile=="expanded":prepare_release.setup(ROOT)
        self.profile_info=expanded_runtime.check_ready() if profile=="expanded" else {"profile":"baseline"}
        if profile not in ("baseline","expanded"):raise ValueError("Choose baseline or expanded profile.")
        self.store=ApplicationStore(database or ROOT/'runtime/web_application.db')
        self.state=Path(state or ROOT/'runtime/web_state');self.state.mkdir(parents=True,exist_ok=True)
        registry=ROOT/'data/web_contact_sources.json'
        self.contacts=ContactBook(self.store,registry) if registry.exists() else ContactBook(self.store)
        entities=ROOT/'data/academic_contact_entities.json'
        self.academic_entities=json.loads(entities.read_text()) if entities.exists() else {'entities':[]}
        self.executor=ThreadPoolExecutor(max_workers=1)
        self.lock=threading.RLock();self.jobs={};self.keys={}
        self.ledger=PaidLedger(self.state/'provider_ledger',limit,openai_client.request)
        self.portal=revised_discovery.RevisedDiscoveryPortal(ROOT,self.state/'discovery')
        self.store.recover();self.seed_contacts()
        academic_contacts.seed_contacts(self.store)

    def seed_contacts(self):
        source=ROOT/'runtime/evaluation_v1/contacts.db'
        with self.store.connection() as c:
            empty=not c.execute('SELECT 1 FROM contacts LIMIT 1').fetchone()
        if empty and source.exists():
            with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as old,self.store.connection(True) as c:
                c.executemany('INSERT OR IGNORE INTO contacts VALUES(?,?,?,?,?,?)',old.execute('SELECT * FROM contacts'))
                c.executemany('INSERT OR IGNORE INTO contact_checks VALUES(?,?,?,?,?,?,?)',old.execute('SELECT * FROM contact_checks'))

    def status(self):
        env=openai_client.load_environment();source=ROOT/'runtime/evaluation_development_v4'
        decision_model=revised_discovery.contribution_matching.model(self.portal.root) if revised_discovery.contribution_matching.enabled(self.portal.root) else None
        return {'key_configured':env['key_configured'],'model':env['generation_model'],'ledger':self.ledger.summary(),
            'recorded_examples_available':source.exists(),'examples':[{'id':k,'title':v} for k,v in DEMO_CASES.items()],
            'data_notice':('Expanded profile: '+str(self.profile_info['projects'])+' curated projects; '+self.profile_info['representation']+' retrieval. Industry evidence covers five bounded themes; query adapter disabled.') if self.profile=='expanded' else 'Baseline V4: curated 250-project semantic pilot. Industry evidence covers heat pumps and forest inventory.',
            'models':{'academic':decision_model or (json.loads((ROOT/'data/workflow_repair/selected_configuration.json').read_text())['academic_model'] if (ROOT/'data/workflow_repair/selected_configuration.json').exists() else academic_matching.MODEL),'market_planner':guided_discovery.market.PLANNER,'market_assessor':decision_model or guided_discovery.market.MATCHER,'market_writer':guided_discovery.market.MATCHER,'embeddings':env['embedding_model']},'runtime_profile':self.profile_info,'portal_available':True,'market_profile_count':self.portal.market_status().get('recommendable_organisations',self.portal.market_status()['searchable_organisations']),'market_corpus':self.portal.market_status(),
            'simulation':True}

    def run(self,rid):
        with self.store.connection() as c:row=c.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone()
        if not row:raise ValueError('Unknown investigation.')
        if row['output_json'] is None:raise ValueError('Investigation has no completed output.')
        return json.loads(row['output_json']),json.loads(row['input_json'])

    def job(self,rid):
        with self.lock:
            if rid in self.jobs:return dict(self.jobs[rid])
        with self.store.connection() as c:row=c.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone()
        if not row:raise ValueError('Unknown job.')
        return {'id':rid,'status':'done' if row['output_json'] else row['status'],
            'result':json.loads(row['output_json']) if row['output_json'] else None,'error':row['error']}

    def submit(self,kind,data,key,callback,paid=False):
        fingerprint=verify_proposal.digest({'kind':kind,'data':data})
        if not isinstance(key,str) or not 8<=len(key)<=100:raise ValueError('Supply a request ID, 8-100 characters.')
        with self.lock:
            if key in self.keys:
                old,rid=self.keys[key]
                if old!=fingerprint:raise ValueError('Request ID was reused for different content.')
                return {'job_id':rid}
            rid=self.store.begin_run(kind,dict(data,runtime_profile=self.profile));self.keys[key]=(fingerprint,rid);self.jobs[rid]={'id':rid,'status':'queued'}
        def execute():
            with self.lock:self.jobs[rid]={'id':rid,'status':'running'}
            try:
                with expanded_runtime.activate(self.profile):
                    if paid:
                        self.ledger.run_id=rid
                        with patch.object(openai_client,'request',side_effect=self.ledger.request):result=callback()
                    else:result=callback()
                self.store.finish_run(rid,result.get('status','completed'),result)
                with self.lock:self.jobs[rid]={'id':rid,'status':'done','result':result}
            except Exception as error:
                self.store.finish_run(rid,'failed',error=str(error))
                with self.lock:self.jobs[rid]={'id':rid,'status':'failed','error':str(error)}
        self.executor.submit(execute)
        return {'job_id':rid}

    def recorded(self,case):
        if case not in DEMO_CASES:raise ValueError('Unknown recorded example.')
        path=ROOT/'runtime/evaluation_development_v4'/(case+'-A1.json')
        if not path.exists():raise ValueError('Recorded examples are not installed; use a live investigation.')
        return json.loads(path.read_text())['result']

    def review(self,rid,role,index,recorded=False):
        run,inputs=self.run(rid);packet=verify_proposal.packet_from_run(run,role,index)
        if recorded:
            case=inputs.get('case');path=ROOT/'runtime/evaluation_development_v4'/(str(case)+'-A2.json')
            if case not in DEMO_CASES or not path.exists():raise ValueError('No recorded review for this investigation. Use live review.')
            saved=json.loads(path.read_text())
            if saved.get('selection',{}).get('role')!=role or saved['selection']['index']!=index:raise ValueError('This example has no recorded review for that proposal. Use live review.')
            if saved['parent_result_sha256']!=verify_proposal.digest(run):raise ValueError('Recorded parent investigation changed.')
            # Storage sorts object keys; reconstruct the exact recorded packet,
            # retaining its original source-reference list order and all checks.
            packet=verify_proposal.packet_from_run(self.recorded(case),role,index)
            report=saved['verification']
            if not verify_proposal.verification_is_current(report,packet):raise ValueError('Recorded review is stale; use live review.')
        else:report=verify_proposal.run_verifier(packet)
        if report['status']!='completed':return report
        selection=self.store.select(rid,role,index,packet,report)
        return {'status':'completed','selection_id':selection,'report':report,'recorded':recorded}

    def draft(self,data):
        selection=self.store.get_selection(data['selection_id']);packet,review=self.store.assert_context(selection)
        sender=data['sender']
        if not isinstance(sender,str):raise ValueError('Supply a sender name.')
        sender=sender.strip()
        if not sender or len(sender)>100 or any(ord(c)<32 for c in sender):raise ValueError('Supply a single-line sender name.')
        if data.get('recipient_confirmed') is not True:raise ValueError('Review and confirm the recipient before drafting.')
        recipient=data['recipient'];validate_message(recipient,'Draft','Draft')
        contact_id=data.get('contact_id')
        contact=self.contacts.confirm(contact_id,recipient,confirmed=True) if contact_id else None
        if contact and (selection['role']=='scientific' and 'academic' not in contact['purposes'] or selection['role']=='industry' and not set(contact['purposes']).intersection(('market_feedback','investment'))):
            raise ValueError('Contact purpose does not match the selected proposal.')
        if data.get('mode') not in ('template','model'):raise ValueError('Choose template or model drafting.')
        existing=self.store.find_message(selection['id'],recipient)
        if existing:return existing
        if data.get('mode')=='template':
            subject='Exploring a research discussion'
            task=packet['profile']['scientific_task']
            purpose='a possible academic collaboration' if selection['role']=='scientific' else 'feedback on a possible industry application'
            body=f'Hello,\n\nMy name is {sender}. My research concerns {task}.\n\nI am exploring {purpose}. I would appreciate a short discussion about your current work, relevant needs and whether there could be a useful connection. I would first like to confirm the available methods, data access and practical requirements rather than assume a fit.\n\nWould you be open to an introductory exchange?\n\nBest regards,\n{sender}'
            return self.store.create_message(selection['id'],recipient,subject,body,{'generator':'editable_template','recipient_confirmation':True,'contact':contact},expected_context=selection['context_hash'])
        result=outreach.generate_email(packet,review,sender)
        if result['status']!='drafted':raise ValueError(result.get('error','Draft generation incomplete.'))
        return self.store.create_message(selection['id'],recipient,result['subject'],result['body'],{'generator':'hosted_model','model':result['model'],'usage':result['usage'],'contact':contact},expected_context=selection['context_hash'])

    def api(self,path,data):
        with expanded_runtime.activate(getattr(self,"profile","baseline")):
            return self._api(path,data)

    def _api(self,path,data):
        key=data.get('request_id')
        if path=='/api/demo-discovery':return self.portal.recorded_demo(data)
        if path=='/api/extract-document':return discovery_portal.extract_document(data)
        if path=='/api/discovery':return self.submit('portal_discovery',data,key,lambda:self.portal.discover(data),paid=data.get('mode','live')=='live')
        if path=='/api/connection-draft':return self.submit('portal_email_draft',data,key,lambda:self.portal.draft(data),paid=data.get('mode','model')=='model')
        if path=='/api/investigate':
            text=data.get('request','')
            if not isinstance(text,str) or not 1<=len(text.strip())<=4000:raise ValueError('Describe the research task, up to 4000 characters.')
            return self.submit('web_investigation',{'request':text},key,lambda:coordinator.run_coordinator(text),paid=True)
        if path=='/api/example':
            case=data.get('case');self.recorded(case)
            return self.submit('recorded_example',{'case':case},key,lambda:self.recorded(case))
        if path=='/api/verify':
            role=data.get('role');index=data.get('index',0)
            if role not in ('scientific','industry') or type(index) is not int or index<0:raise ValueError('Select one proposal.')
            return self.submit('web_verification',data,key,lambda:self.review(data['run_id'],role,index,data.get('recorded') is True),paid=data.get('recorded') is not True)
        if path=='/api/contacts':
            selected=self.store.get_selection(data['selection_id']);packet=json.loads(selected['packet_json']);proposal=packet['proposal']
            entity='project:'+proposal['project_id'] if 'project_id' in proposal else ''
            refs=[entity]
            if selection_role(selected)=='industry':
                text=' '.join(str(n.get('publisher',''))+' '+str(n.get('source_id','')) for group in proposal.get('evidence',{}).values() for n in group).casefold()
                if 'arbonaut' in text:refs.append('arbonaut')
            else:
                refs.extend(academic_contacts.matching_entities(proposal.get('academic_participants',[]),self.academic_entities))
            if selection_role(selected)=='scientific':
                candidates=academic_contacts.scoped_suggestions(self.contacts,refs,json.dumps(packet,ensure_ascii=False))
            else:
                candidates=[c for source in self.contacts.sources.values() if source['entity_id'] in refs for c in self.contacts.suggest(source['entity_id'])]
            return {'contacts':list({c['id']:c for c in candidates}.values()),'notice':'Published institution or specialist-unit routes are not verified project-team contacts, interest or deliverability. Recheck the official source and confirm relevance; enter a reviewed address manually if needed.'}
        if path=='/api/draft':
            return self.submit('web_draft',data,key,lambda:self.draft(data),paid=data.get('mode')!='template')
        if path=='/api/edit':return self.store.edit_message(data['id'],data['version'],data['recipient'],data['subject'],data['body'])
        if path=='/api/approve':return self.store.approve_message(data['id'],data['version'],data['hash'],reviewed=data.get('reviewed') is True)
        if path=='/api/mock-send':return self.store.submit_message(data['id'],data['version'],data['hash'])
        raise ValueError('Unknown operation.')


def selection_role(selection):return selection['role']


def handler(application):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,status,value,mime='application/json'):
            body=json.dumps(value,ensure_ascii=False).encode() if mime=='application/json' else value
            self.send_response(status);self.send_header('Content-Type',mime+'; charset=utf-8');self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
            self.end_headers();self.wfile.write(body)
        def local(self):
            allowed={'localhost','127.0.0.1'};host=urlsplit('http://'+self.headers.get('Host','')).hostname
            origin=self.headers.get('Origin')
            if host not in allowed:return False
            if origin:
                parsed=urlsplit(origin)
                if parsed.scheme!='http' or parsed.hostname not in allowed or parsed.port!=self.server.server_port:return False
            return True
        def do_GET(self):
            if not self.local():return self.send(403,{'error':'Local access only.'})
            path=urlsplit(self.path).path
            try:
                if path=='/api/status':return self.send(200,application.status())
                if path.startswith('/api/jobs/'):return self.send(200,application.job(path.rsplit('/',1)[-1]))
                if path=='/api/history':
                    with application.store.connection() as c:rows=[dict(r) for r in c.execute('SELECT id,kind,status,created_at FROM runs ORDER BY created_at DESC LIMIT 30')]
                    return self.send(200,{'runs':rows})
                assets={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
                if path.startswith('/assets/'):
                    asset=(ROOT/'web'/path.lstrip('/')).resolve()
                    if not asset.is_relative_to((ROOT/'web/assets').resolve()) or not asset.is_file():return self.send(404,{'error':'Not found.'})
                    return self.send(200,asset.read_bytes(),mimetypes.guess_type(asset.name)[0] or 'application/octet-stream')
                if path not in assets:return self.send(404,{'error':'Not found.'})
                name,mime=assets[path];return self.send(200,(ROOT/'web'/name).read_bytes(),mime)
            except (ValueError,KeyError,OSError) as error:return self.send(400,{'error':str(error)})
        def do_POST(self):
            if not self.local() or self.headers.get('X-ResearchBridge')!='1':return self.send(403,{'error':'Local application request required.'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                maximum=3000000 if urlsplit(self.path).path=='/api/extract-document' else 120000
                if not 0<length<=maximum or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('The request must be a JSON object within the endpoint size limit.')
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict):raise ValueError('JSON object required.')
                return self.send(200,application.api(urlsplit(self.path).path,data))
            except (ValueError,KeyError,TypeError,OSError,sqlite3.Error) as error:return self.send(400,{'error':str(error)})
    return Handler


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8765);p.add_argument('--db',type=Path);p.add_argument('--state',type=Path);p.add_argument('--max-cost-usd',type=float,default=.50);p.add_argument('--profile',choices=['baseline','expanded'],default='baseline');a=p.parse_args()
    app=WebApplication(a.db,a.state,a.max_cost_usd,a.profile);server=ThreadingHTTPServer(('127.0.0.1',a.port),handler(app))
    print(f'ResearchBridge EU: http://127.0.0.1:{server.server_port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();app.executor.shutdown(wait=True)
if __name__=='__main__':main()
