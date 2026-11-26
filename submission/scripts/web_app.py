"""Local HTML application: source-bound academic and market discovery with editable email drafts."""
import argparse
import hashlib
import mimetypes
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import threading
from urllib.parse import urlsplit
from unittest.mock import patch
try:
    from . import openai_client, discovery_portal, guided_discovery, prepare_release, revised_discovery, academic_matching
    from .application_store import ApplicationStore
    from .evaluation_transport import PaidLedger
except ImportError:
    import openai_client, discovery_portal, guided_discovery, prepare_release, revised_discovery, academic_matching
    from application_store import ApplicationStore
    from evaluation_transport import PaidLedger
ROOT=Path(__file__).resolve().parent.parent


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


class WebApplication:
    def __init__(self,database=None,state=None,limit=5.0):
        self.corpus=prepare_release.setup(ROOT)
        self.store=ApplicationStore(database or ROOT/'runtime/web_application.db')
        self.state=Path(state or ROOT/'runtime/web_state');self.state.mkdir(parents=True,exist_ok=True)
        self.executor=ThreadPoolExecutor(max_workers=1)
        self.lock=threading.RLock();self.jobs={};self.keys={}
        self.ledger=PaidLedger(self.state/'provider_ledger',limit,openai_client.request)
        self.portal=revised_discovery.RevisedDiscoveryPortal(ROOT,self.state/'discovery')
        self.store.recover()

    def status(self):
        env=openai_client.load_environment()
        decision_model=revised_discovery.contribution_matching.model(self.portal.root) if revised_discovery.contribution_matching.enabled(self.portal.root) else None
        market=self.portal.market_status()
        return {'key_configured':env['key_configured'],'model':env['generation_model'],'ledger':self.ledger.summary(),
            'models':{'academic':decision_model or (json.loads((ROOT/'data/workflow_repair/selected_configuration.json').read_text())['academic_model'] if (ROOT/'data/workflow_repair/selected_configuration.json').exists() else academic_matching.MODEL),'market_planner':guided_discovery.market.PLANNER,'market_assessor':decision_model or guided_discovery.market.MATCHER,'market_writer':guided_discovery.market.MATCHER,'embeddings':env['embedding_model']},
            'academic_corpus':{'projects':self.corpus['projects'],'document_vectors':self.corpus['document_vectors']},
            'portal_available':True,'market_profile_count':market.get('recommendable_organisations',market['searchable_organisations']),'market_corpus':market,
            'simulation':True}

    def job(self,rid):
        with self.lock:
            if rid in self.jobs:return dict(self.jobs[rid])
        with self.store.connection() as c:row=c.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone()
        if not row:raise ValueError('Unknown job.')
        return {'id':rid,'status':'done' if row['output_json'] else row['status'],
            'result':json.loads(row['output_json']) if row['output_json'] else None,'error':row['error']}

    def submit(self,kind,data,key,callback,paid=False):
        fingerprint=digest({'kind':kind,'data':data})
        if not isinstance(key,str) or not 8<=len(key)<=100:raise ValueError('Supply a request ID, 8-100 characters.')
        with self.lock:
            if key in self.keys:
                old,rid=self.keys[key]
                if old!=fingerprint:raise ValueError('Request ID was reused for different content.')
                return {'job_id':rid}
            rid=self.store.begin_run(kind,data);self.keys[key]=(fingerprint,rid);self.jobs[rid]={'id':rid,'status':'queued'}
        def execute():
            with self.lock:self.jobs[rid]={'id':rid,'status':'running'}
            try:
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

    def api(self,path,data):
        key=data.get('request_id')
        if path=='/api/demo-discovery':return self.portal.recorded_demo(data)
        if path=='/api/extract-document':return discovery_portal.extract_document(data)
        if path=='/api/discovery' and (saved:=self.portal.saved_run(data)):return self.submit('portal_discovery',data,key,lambda:self.portal.replay_saved(saved))
        if path=='/api/discovery':return self.submit('portal_discovery',data,key,lambda:self.portal.discover(data),paid=data.get('mode','live')=='live')
        if path=='/api/connection-draft':return self.submit('portal_email_draft',data,key,lambda:self.portal.draft(data),paid=data.get('mode','model')=='model')
        raise ValueError('Unknown operation.')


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
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8765);p.add_argument('--db',type=Path);p.add_argument('--state',type=Path);p.add_argument('--max-cost-usd',type=float,default=5.0);a=p.parse_args()
    app=WebApplication(a.db,a.state,a.max_cost_usd);server=ThreadingHTTPServer(('127.0.0.1',a.port),handler(app))
    print(f'ResearchBridge EU: http://127.0.0.1:{server.server_port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();app.executor.shutdown(wait=True)
if __name__=='__main__':main()
