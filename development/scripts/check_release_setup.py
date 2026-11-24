"""Verify the tracked working tree in an isolated checkout, without credentials/API calls."""
import argparse,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
CHECK=r'''
import base64,json,threading,time,urllib.request
from http.server import ThreadingHTTPServer
from scripts.prepare_release import setup
from scripts.web_app import WebApplication,handler
from scripts import openai_client
assert not openai_client.load_environment()['key_configured']
assets=setup();app=WebApplication(profile='expanded')
server=ThreadingHTTPServer(('127.0.0.1',0),handler(app));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
base='http://127.0.0.1:'+str(server.server_port)
def request(path,data=None):
 headers={'X-ResearchBridge':'1','Content-Type':'application/json'}
 r=urllib.request.Request(base+path,data=None if data is None else json.dumps(data).encode(),headers=headers)
 with urllib.request.urlopen(r,timeout=20) as response:return json.load(response)
def job(path,data):
 pending=request(path,data)
 for _ in range(200):
  out=request('/api/jobs/'+pending['job_id'])
  if out['status']=='done':return out['result']
  if out['status']=='failed':raise RuntimeError(out['error'])
  time.sleep(.05)
 raise RuntimeError('Local test job timed out')
try:
 status=request('/api/status');assert status['portal_available'] and not status['key_configured']
 abstract='We investigate industrial heat pump instrumentation and temperature measurement and seek academic and manufacturing collaborators.'
 extracted=request('/api/extract-document',{'filename':'research.txt','data_base64':base64.b64encode(abstract.encode()).decode()});assert extracted['text']==abstract
 run=job('/api/discovery',{'abstract':abstract,'mode':'local','purpose':'collaboration','request_id':'clean-check-discovery'})
 match=next(m for m in run['matches'] if m['kind']=='market' and m.get('email'))
 draft=job('/api/connection-draft',{'discovery_id':run['id'],'match_id':match['id'],'sender':'Demo Researcher','mode':'template','request_id':'clean-check-draft'})
 assert draft['recipient']==match['email'] and draft['status']=='drafted'
 assert app.ledger.summary()['physical_provider_attempts']==0
 print(json.dumps({'assets':assets,'http_status':True,'local_discovery_matches':len(run['matches']),'sourced_template_recipient':True,'txt_upload':True,'api_requests':0,'credentials_copied':False,'email_sent':False}))
finally:
 server.shutdown();server.server_close();app.executor.shutdown(wait=True)
'''
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--keep',action='store_true');args=p.parse_args()
    target=Path(tempfile.mkdtemp(prefix='researchbridge-clean-release-'))
    try:
        files=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines()
        for name in files:
            path=Path(name)
            if path.name=='.env' or path.parts[0] in ('.git','runtime'):raise ValueError('Private state must not enter release checkout.')
            source=ROOT/path
            if source.is_file():
                destination=target/path;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,destination)
        env={k:v for k,v in os.environ.items() if k not in ('OPENAI_API_KEY','RAG_EMBEDDING_MODEL','RAG_GENERATION_MODEL')}
        result=subprocess.run([sys.executable,'-c',CHECK],cwd=target,env=env,capture_output=True,text=True,timeout=120)
        if result.returncode:raise RuntimeError(result.stderr[-1800:])
        report=json.loads(result.stdout.splitlines()[-1]);report['verification_scope']='Clean working-tree checkout on this machine, not a different teammate/OS.';report['source_files']=len(files)
        if args.keep:report['checkout']=str(target)
        output=ROOT/'reports/release_setup_verification.json';output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:
        if not args.keep:shutil.rmtree(target)
if __name__=='__main__':main()
