"""Development-only A0/A1 comparison and paired A2 review over explicitly frozen evidence."""
import argparse
from contextlib import contextmanager, closing
import copy
import datetime as dt
import fcntl
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import subprocess
from unittest.mock import patch

try:
    from . import coordinator, verify_proposal, openai_client
    from .single_agent import run_single_agent
    from .scientific_agent import AcademicTools
    from .industry_knowledge import IndustryKnowledge
    from .rag_pilot import retrieve
    from .read_project import read_project
    from .execution_budget import RunBudget
    from .prepare_evaluation import ROOT, FREEZE, check_freeze, file_hash, model_input
    from .refresh_data import write_json
    from .evaluation_transport import PaidLedger, PRICING
except ImportError:
    import coordinator, verify_proposal, openai_client
    from single_agent import run_single_agent
    from scientific_agent import AcademicTools
    from industry_knowledge import IndustryKnowledge
    from rag_pilot import retrieve
    from read_project import read_project
    from execution_budget import RunBudget
    from prepare_evaluation import ROOT, FREEZE, check_freeze, file_hash, model_input
    from refresh_data import write_json
    from evaluation_transport import PaidLedger, PRICING


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def preflight():
    checked=check_freeze()
    frozen=json.loads(FREEZE.read_text())
    assets={Path(r['path']).name:ROOT/r['path'] for r in frozen['assets']}
    protocol=json.loads(assets['evaluation_protocol.json'].read_text())
    # Only development is loaded for execution; there is no held-out execution option.
    cases=json.loads(assets['evaluation_development_cases.json'].read_text())['cases']
    if len({c['id'] for c in cases})!=len(cases):raise ValueError('Duplicate development case.')
    settings=openai_client.load_environment()
    with closing(sqlite3.connect(assets['rag_pilot.db'].resolve().as_uri()+'?mode=ro',uri=True)) as db:
        pilot_date=db.execute("SELECT value FROM metadata WHERE key='as_of'").fetchone()[0]
    code={str(p.relative_to(ROOT)):file_hash(p) for p in sorted((ROOT/'scripts').glob('*.py'))}
    status=subprocess.run(['git','status','--porcelain'],cwd=ROOT,capture_output=True,text=True,check=True).stdout
    commit=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    return {'status':'ready' if not status.strip() else 'commit_required_before_paid_run',
        'fingerprints_match':checked['fingerprints_match'],'models':frozen['models'],'pricing':PRICING,
        'code_revision':commit,'code_hashes':code,'uncommitted_paths':status.splitlines(),
        'frozen_manifest_sha256':file_hash(FREEZE),'protocol_sha256':file_hash(assets['evaluation_protocol.json']),
        'assets':{name:str(path) for name,path in assets.items()},'cases':cases,'protocol':protocol,
        'academic_as_of':pilot_date,'prepared_effective_as_of':frozen['effective_as_of'],
        'date_note':'AcademicTools enforces the pilot construction date. Both arms use that same frozen date; the later preparation date is not silently treated as a new corpus date.',
        'paid_calls':0,'api_availability':'Not tested by preflight; no automatic model substitution.'}


class FrozenSources:
    def __init__(self,config):self.assets={k:Path(v) for k,v in config['assets'].items()};self.as_of=config['academic_as_of']
    def academic(self):return AcademicTools('pilot_semantic',catalogue=self.assets['researchbridge.db'],pilot=self.assets['rag_pilot.db'],cache=self.assets['rag_embeddings.db'],as_of=self.as_of)
    def industry(self,method='semantic'):return IndustryKnowledge(path=self.assets['industry_evidence.json'],cache=self.assets['industry_embeddings.json'],method=method)

    @contextmanager
    def l4(self):
        # Sequential experimental adapter: replace constructors only, never model replies or findings.
        with patch.object(coordinator,'AcademicTools',side_effect=lambda *a,**kw:self.academic()),patch.object(coordinator,'IndustryKnowledge',side_effect=lambda *a,**kw:self.industry(kw.get('method','semantic'))):
            yield

    @contextmanager
    def verification(self):
        def read(identifier):return read_project(identifier,self.assets['researchbridge.db'])
        def search(query,**kw):
            result=retrieve(query,'bm25',self.assets['rag_pilot.db'],self.assets['rag_embeddings.db'],limit=2)
            return {'results':result['passages']}
        with patch.object(verify_proposal,'read_project',side_effect=read),patch.object(verify_proposal,'search_projects',side_effect=search),patch.object(verify_proposal,'IndustryKnowledge',side_effect=lambda *a,**kw:self.industry('bm25')):
            yield


def discovery_budget(protocol,arm):
    n=protocol['discovery_limits']
    return RunBudget(max_models=n['model_calls'],max_tools=n['tool_calls'],max_embeddings=n['embedding_calls'],
        max_delegations=n['delegations_A0' if arm=='A0' else 'delegations_A1'],seconds=n['seconds'])


def normalise(result):
    findings=result.get('findings') or {}
    return {'status':result['status'],
        'clarification_questions':(result.get('intake') or {}).get('clarification_questions',[]),
        'scientific_recommendations':(findings.get('scientific') or {}).get('recommendations',[]),
        'industry_opportunities':(findings.get('industry') or {}).get('opportunities',[]),
        'coverage_gaps':result.get('coverage_gaps',[]),
        'coverage_explanations':result.get('coverage_explanations',[]),
        'error':result.get('error'),'unresolved':result.get('unresolved',[])}


def execute_case(case,arm,config,sources=None):
    if arm not in ('A0','A1'):raise ValueError('Discovery arm must be A0 or A1.')
    sources=sources or FrozenSources(config)
    # Do not pass expected scope, witness IDs or rubric into the model functions.
    supplied=model_input(case,config['academic_as_of'])
    budget=discovery_budget(config['protocol'],arm);model=config['models']['generation']
    if arm=='A0':result=run_single_agent(supplied['request'],sources.academic(),sources.industry(),budget,model)
    else:
        with sources.l4():result=coordinator.run_coordinator(supplied['request'],budget=budget,model=model,as_of=supplied['as_of'])
    counts=result['budget']['counts'];limits=result['budget']['limits']
    return {'case_id':case['id'],'arm':arm,'result':result,'normalised':normalise(result),
        'mechanical':{'route_matches_reference':result['route']==case['expected_route'],
            'within_shared_limits':all(counts[k]<=limits[k] for k in counts)},
        'human_quality':'pending','notice':'Mechanical checks are not useful/factually supported-case scores.'}


def selected_verification(case,saved,config,sources=None):
    if saved['arm']!='A1':raise ValueError('A2 must reuse a saved A1 output.')
    role=case['verify_selected_role'];base=saved['result']
    result={'case_id':case['id'],'arm':'A2','parent_result_sha256':digest(base),
        'normalised':copy.deepcopy(saved['normalised']),'human_quality':'pending','selection':{'role':role,'index':case['verify_selected_index']}}
    if role is None or base['status'] not in ('completed','partial'):
        result.update(status='not_applicable',reason='No selected review for clarification, unsupported sector or failed investigation.');return result
    try:packet=verify_proposal.packet_from_run(base,role,case['verify_selected_index'])
    except (ValueError,KeyError) as error:
        result.update(status='not_applicable',reason=str(error));return result
    n=config['protocol']['verification_limits'];budget=RunBudget(max_models=n['model_calls'],max_tools=n['tool_calls'],
        max_embeddings=n['embedding_calls'],max_delegations=n['delegations'],seconds=n['seconds'])
    sources=sources or FrozenSources(config)
    with sources.verification():report=verify_proposal.run_verifier(packet,budget=budget,model=config['models']['generation'])
    result.update(status=report['status'],verification=report)
    result['normalised']['selected_claim_review']={'coverage':report.get('coverage'),'checks':report.get('checks'),
        'notice':'Added source-bound review; original unsupported claims retain their original quality assessment.'}
    return result


def export_review(records,cases,output):
    lookup={c['id']:c for c in cases};packets=[];key={};templates=[]
    dimensions=['task_fit','evidence_support','citation_quality','actionability','uncertainty','clarification_or_abstention']
    for record in records:
        review_id=digest({'seed':20261117,'case':record['case_id'],'arm':record['arm']})[:12]
        key[review_id]={'case_id':record['case_id'],'arm':record['arm']}
        packets.append({'review_id':review_id,'request':lookup[record['case_id']]['request'],'output':record['normalised']})
        templates.append({'review_id':review_id,'reviewer':None,'scores':{d:None for d in dimensions},
            'na_reasons':{},'required_behaviours_met':None,'critical_failures':[], 'source_review_notes':[], 'acceptable':None})
    if len(key)!=len(records):raise ValueError('Duplicate review identity; do not merge distinct observations.')
    grading_status='awaiting_human_review'
    grading_path=output/'grading_template.json'
    if grading_path.exists():
        previous=json.loads(grading_path.read_text())
        previous_packets=json.loads((output/'review_packets.json').read_text())['packets']
        old_packets={p['review_id']:p for p in previous_packets};new_packets={p['review_id']:p for p in packets}
        if any(identity in new_packets and old!=new_packets[identity] for identity,old in old_packets.items()):
            raise ValueError('Previously exported answers changed; use a new directory and preserve earlier grades.')
        old_rows={row['review_id']:row for row in previous['rows']}
        if len(old_rows)!=len(previous['rows']) or set(old_rows)!=set(old_packets):
            raise ValueError('Existing reviewer rows do not match this export; preserve them and inspect.')
        previous_key=json.loads((output/'review_key.json').read_text())
        # A resumed run reconstitutes its records incrementally. Preserve already-exported rows
        # not yet visited in this pass rather than deleting the reviewer's later answers.
        for identity,packet in old_packets.items():
            if identity in new_packets:continue
            if previous_key[identity]['case_id'] not in lookup:
                raise ValueError('Selected case set changed; use a new review directory.')
            packets.append(packet);templates.append(old_rows[identity]);key[identity]=previous_key[identity]
        templates=[old_rows.get(row['review_id'],row) for row in templates]
        grading_status=previous.get('status',grading_status)
    packets.sort(key=lambda p:p['review_id'])
    random.Random(20261117).shuffle(packets)
    write_json(output/'review_packets.json',{'notice':'Arm identities hidden in a separate key; review text may reveal verification. Do not show audit traces/key to a blinded reviewer.','packets':packets})
    write_json(grading_path,{'status':grading_status,'rows':templates})
    write_json(output/'review_key.json',key)


def run_development(output,max_cost,cases=None):
    config=preflight()
    if config['status']!='ready':raise ValueError('Commit the reviewed implementation/protocol before paid runs, as required by the agreed execution gate.')
    selected=config['cases']
    if cases:
        if not set(cases)<={c['id'] for c in selected}:raise ValueError('Only known development IDs are allowed; held-out execution is disabled.')
        selected=[c for c in selected if c['id'] in cases]
    if not isinstance(max_cost,(int,float)) or not 0<max_cost<=5:
        raise ValueError('Set an explicit positive spending ceiling of at most USD 5.')
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    lock=(output/'.run.lock').open('a+')
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        plan=[(case,arm) for case in selected for arm in ('A0','A1')]
        random.Random(config['protocol']['run_plan']['seed']).shuffle(plan)
        execution={k:v for k,v in config.items() if k not in ('cases','protocol','uncommitted_paths')}
        execution.update(case_ids=[c['id'] for c in selected],order=[c['id']+'-'+a for c,a in plan],max_cost_usd=max_cost,
            source_gate='committed_clean_tree',created_at=dt.datetime.now(dt.timezone.utc).isoformat(),
            transport='uninterrupted_live_http',verifier_search_scope='Frozen pilot BM25 plus retained industry notes; no corpus widening.')
        fingerprint=digest({k:v for k,v in execution.items() if k!='created_at'})
        execution['execution_fingerprint']=fingerprint
        manifest=output/'execution_manifest.json'
        if manifest.exists() and json.loads(manifest.read_text())['execution_fingerprint']!=fingerprint:
            raise ValueError('Execution settings changed; choose a new output directory.')
        if not manifest.exists():write_json(manifest,execution)
        ledger=PaidLedger(output/'provider_ledger',max_cost,openai_client.request)
        if ledger.summary()['unknown_or_interrupted_attempts']:
            raise ValueError('Reconcile uncertain provider attempts before resuming the experiment.')
        records=[];sources=FrozenSources(config)
        stop_reason=None
        for case,arm in plan:
            label=case['id']+'-'+arm;target=output/(label+'.json');ledger.run_id=label
            if target.exists():record=json.loads(target.read_text())
            else:
                if (output/(label+'.started')).exists():raise ValueError('Interrupted experiment detected; no automatic rerun: '+label)
                write_json(output/(label+'.started'),{'status':'started','notice':'Do not automatically rerun an interrupted experiment.'})
                with patch.object(openai_client,'request',side_effect=ledger.request):record=execute_case(case,arm,config,sources)
                write_json(target,record)
            records.append(record)
            if arm=='A1' and not ledger.halt_reason:
                target=output/(case['id']+'-A2.json');ledger.run_id=case['id']+'-A2'
                if target.exists():
                    review=json.loads(target.read_text())
                    if review['parent_result_sha256']!=digest(record['result']):raise ValueError('Saved A2 parent no longer matches A1.')
                else:
                    marker=output/(case['id']+'-A2.started')
                    if marker.exists():raise ValueError('Interrupted selected review detected; no automatic rerun.')
                    write_json(marker,{'status':'started','parent_sha256':digest(record['result'])})
                    with patch.object(openai_client,'request',side_effect=ledger.request):review=selected_verification(case,record,config,sources)
                    write_json(target,review)
                records.append(review)
            export_review(records,selected,output)
            write_json(output/'summary.json',{'status':'stopped_spending_or_transport_gate' if ledger.halt_reason else 'development_outputs_collected_quality_pending','completed_record_count':len(records),
                'ledger':ledger.summary(),'mechanical':[{'case_id':r['case_id'],'arm':r['arm'],'checks':r.get('mechanical')} for r in records],
                'human_quality':'pending','stop_reason':ledger.halt_reason,'notice':'No automatic usefulness/factuality verdict. Interrupted/failed outputs are retained; no cherry-picking.'})
            if ledger.halt_reason:
                stop_reason=ledger.halt_reason;break
        check_freeze()  # Detect accidental source/model drift; never certify a changed-corpus run.
        for name,expected in config['code_hashes'].items():
            if file_hash(ROOT/name)!=expected:raise ValueError('Executable source changed during evaluation: '+name)
        return {'status':'stopped_spending_or_transport_gate' if stop_reason else 'development_outputs_collected_quality_pending','records':len(records),'stop_reason':stop_reason,'ledger':ledger.summary()}
    finally:
        lock.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true',help='Paid development only; requires a committed clean source tree.')
    parser.add_argument('--output',type=Path,default=ROOT/'runtime/evaluation_development_v1')
    parser.add_argument('--max-cost-usd',type=float,help='Explicit standard-price estimate ceiling, 0 < limit <= 5.')
    parser.add_argument('--case',action='append',help='Optional development IDs only; use a new directory for a smoke subset.')
    args=parser.parse_args()
    try:
        if args.run:
            if args.max_cost_usd is None:raise ValueError('Set --max-cost-usd explicitly before paid execution.')
            result=run_development(args.output,args.max_cost_usd,args.case)
        else:
            config=preflight();result={k:config[k] for k in ('status','fingerprints_match','models','code_revision','uncommitted_paths','academic_as_of','prepared_effective_as_of','date_note','api_availability')}
            result.update(development_cases=len(config['cases']),planned_discovery_runs=20,heldout_execution='disabled',paid_calls=0)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError,RuntimeError,OSError,KeyError,sqlite3.Error,subprocess.CalledProcessError) as error:
        parser.exit(1,'Evaluation could not complete: '+str(error)+'\n')


if __name__=='__main__':main()
