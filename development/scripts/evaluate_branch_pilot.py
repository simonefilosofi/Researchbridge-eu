"""Frozen paired development pilot: fresh old/new decisions, separate branch RAGAS.

Explicit $2 cumulative ledger. No new final/production claim, sending or commits.
"""
import argparse,asyncio,copy,gzip,hashlib,importlib.metadata,importlib.util,json,math,statistics,sys
from pathlib import Path
from unittest.mock import patch
try:
    from . import prepare_branch_evaluation as prep,contribution_matching as candidate,guided_discovery,revised_discovery
    from . import academic_matching,openai_client as api,evaluation_transport as transport,evaluate_complete_workflow as workflow,evaluate_ragas_mini as ragas_adapter
except ImportError:
    import prepare_branch_evaluation as prep,contribution_matching as candidate,guided_discovery,revised_discovery
    import academic_matching,openai_client as api,evaluation_transport as transport,evaluate_complete_workflow as workflow,evaluate_ragas_mini as ragas_adapter
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/branch_pilot';RUN=ROOT/'runtime/branch_pilot'
CAP=2.;IDS=('F01','F02','F03','F08');ARMS=('previous','candidate');K=3
read=prep.load;write=prep.save
FILES=['scripts/evaluate_branch_pilot.py','scripts/prepare_branch_evaluation.py','scripts/contribution_matching.py','scripts/revised_discovery.py','scripts/guided_discovery.py','scripts/web_app.py','scripts/evaluate_complete_workflow.py','scripts/evaluate_ragas_mini.py','scripts/evaluation_transport.py','scripts/openai_client.py','data/matching_policy.json','data/contribution_release/protocol.json','data/contribution_release/evidence_manifest.json','data/contribution_release/evidence.jsonl.gz','data/contribution_release/cases.json','data/academic_contact_entities.json','data/academic_contact_sources.json','data/branch_evaluation/candidate_manifest.json']

def ledger():
    api.load_environment()
    transport.RATES[candidate.MODEL]={'input':2.5,'cached':.25,'output':15.}
    transport.RATES[ragas_adapter.MODEL]=dict(transport.CLAUDE_RATES)
    transport.PRICING={'checked_at':'2026-11-23','sources':['https://developers.openai.com/api/docs/models/gpt-5.4','https://developers.openai.com/api/docs/models/gpt-5.4-mini','https://developers.openai.com/api/docs/models/text-embedding-3-small'],'notice':'USD token estimates, not invoice. One cumulative $2 ceiling for both fresh arms, drafts, RAGAS and metric embeddings. No automatic increase.'}
    provider=api.request
    def retain(endpoint,payload,timeout=90):
        seq=len(list((RUN/'ledger').glob('*.json')))
        write(RUN/'requests'/f'{seq:05}.json',{'endpoint':endpoint,'payload':payload})
        response=provider(endpoint,payload,timeout=timeout);write(RUN/'responses'/f'{seq:05}.json',response);return response
    return transport.PaidLedger(RUN/'ledger',CAP,retain)

def previous_portal(records):
    """Load only the three archived changed modules; unchanged dependencies are shared."""
    import scripts
    old_protocol=read(ROOT/'data/contribution_release/protocol.json')
    modules={}
    for name in ('contribution_matching','guided_discovery','revised_discovery'):
        key='scripts/'+name+'.py';text=records['source_snapshot/'+key.replace('/','__')+'.json']['text']
        if hashlib.sha256(text.encode()).hexdigest()!=old_protocol['hashes'][key]:raise ValueError('Archived code mismatch')
        path=RUN/'previous_code'/(name+'.py');path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
        spec=importlib.util.spec_from_file_location('scripts._branch_pilot_previous_'+name,path);module=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=module
        with patch.object(scripts,'guided_discovery',modules.get('guided_discovery',guided_discovery)),patch.object(scripts,'contribution_matching',modules.get('contribution_matching',candidate)):
            spec.loader.exec_module(module)
        modules[name]=module
    return modules['revised_discovery'].RevisedDiscoveryPortal

def freeze():
    if (DATA/'protocol.json').exists():return checked()
    if list((RUN/'ledger').glob('*.json')):raise ValueError('Cannot freeze after spending')
    version=importlib.metadata.version('ragas')
    if version!='0.4.4':raise ValueError('Use the already installed RAGAS 0.4.4 environment')
    records=prep.read_archive(ROOT);cases={c['id']:c for c in read(ROOT/'data/contribution_release/cases.json')['cases']}
    for n,h in read(ROOT/'data/branch_evaluation/candidate_manifest.json')['hashes'].items():
        if prep.sha(ROOT/n)!=h:raise ValueError('Candidate changed before pilot: '+n)
    old=read(ROOT/'data/contribution_release/protocol.json')['hashes']
    allowed={'scripts/contribution_matching.py','scripts/revised_discovery.py','scripts/guided_discovery.py','data/matching_policy.json'}
    for n,h in old.items():
        if n not in allowed and prep.sha(ROOT/n)!=h:raise ValueError('Unaccounted dependency difference: '+n)
    for cid in IDS:
        write(DATA/'cases'/(cid+'.json'),cases[cid])
        write(DATA/'pools'/(cid+'.json'),records['pools/'+cid+'.json'])
        write(DATA/'labels'/(cid+'.json'),records['labels/'+cid+'.json'])
    write(DATA/'sender.json',prep.sender_fixture(records))
    for name in ('contribution_matching','guided_discovery','revised_discovery'):
        key='scripts/'+name+'.py';write(DATA/'previous_code'/(name+'.json'),records['source_snapshot/'+key.replace('/','__')+'.json'])
    selected_files=FILES+[str(p.relative_to(ROOT)) for p in DATA.rglob('*.json')]
    protocol={'created_at':workflow.now(),'budget_usd':CAP,'case_ids':IDS,'arms':ARMS,'generation_order':'case-major; previous/candidate order alternates across cases; each generated once',
        'scope':'Four consumed synthetic requests, chosen before new execution: heat measurements/direct, forest method/complementary, coating weak overlap, unsupported investor/optional academic. Paired development diagnostic, not held-out evaluation or production accuracy.',
        'comparison':'Fresh previous and candidate selections, verification and model drafts through actual WebApplication jobs. Shared frozen planner/retrieval packets and contacts; no new planning/retrieval or corpus embeddings. Archived previous three modules restored in isolation; candidate receives full request context as its actual prepare contract now does. Everything else unchanged.',
        'labels':'Existing source labels precede historical answers; reused unchanged after exact source/recipient checks. They are same-family model judgements, not human truth. No new paid custom overall judge, strict full-workflow score, 8/10 target or favourable grade selection.',
        'ragas_version':version,'ragas_judge':ragas_adapter.MODEL,'embedding_model':ragas_adapter.EMBEDDING,'reasoning':'effort '+api.anthropic_client.JUDGE_EFFORT if ragas_adapter.MODEL.startswith('claude-') else 'none','faithfulness_max_output_tokens':max(4096,api.anthropic_client.MIN_MAX_TOKENS) if ragas_adapter.MODEL.startswith('claude-') else 4096,'other_metric_max_output_tokens':max(768,api.anthropic_client.MIN_MAX_TOKENS) if ragas_adapter.MODEL.startswith('claude-') else 768,'relevance_strictness':3,
        'metrics':['recommendation_faithfulness','answer_relevancy','context_precision_at_3','email_faithfulness'],
        'context_precision':'Actual unchanged first three retrieved sources per branch, never selected-source filtering. Standard RAGAS no-reference context precision on this fixed prefix; not full-pool precision or exhaustive recall.',
        'rendering':'Same deterministic branch adapter in both arms: generated visible recommendation text/selected quote/contact cautions, source-reader descriptions as full contexts; email body verbatim with bound source and labelled user research/sender reference. Branch-task projection retains full original request separately.',
        'coverage':'Every returned recommendation scored, including weak optional ones. No recommendation => RAGAS NA, not a perfect score. Report task/source behaviour and requested coverage separately. Paired means use identical scored case IDs; coverage and all individual outcomes retained. Email and recommendation faithfulness are not averaged.',
        'execution':'Sequential, unchanged actual RAGAS prompts/algorithms, provider/parser retries disabled, first outcomes retained. Metric-major; case/arm order alternates. Stop on budget/uncertain usage; missing coverage explicit; no silent retry or post-result product changes.',
        'no_sending':'No email client or actual sending; no credentials in artifacts.',
        'hashes':{name:prep.sha(ROOT/name) for name in sorted(set(selected_files))}}
    write(DATA/'protocol.json',protocol)
    write(DATA/'environment.json',{'python':sys.version,'packages':{d.metadata['Name']:d.version for d in importlib.metadata.distributions()}})
    return protocol

def checked():
    p=read(DATA/'protocol.json')
    for name,digest in p['hashes'].items():
        if prep.sha(ROOT/name)!=digest:raise ValueError('Frozen pilot input changed: '+name)
    if importlib.metadata.version('ragas')!=p['ragas_version']:raise ValueError('RAGAS version changed')
    return p

def preflight():
    freeze();records=prep.read_archive(ROOT);previous=previous_portal(records)
    for arm,cls in [('previous',previous),('candidate',revised_discovery.RevisedDiscoveryPortal)]:
        portal=cls(ROOT,RUN/'preflight'/arm)
        for cid in IDS:
            packet=read(DATA/'pools'/(cid+'.json'));prepared=copy.deepcopy(packet['prepared'])
            with patch.object(academic_matching,'retrieve',return_value=copy.deepcopy(packet['academic_retrieval'])):
                cards=portal.academic_cards(prepared,assess=False)
            market,_=portal.market_cards(prepared,assessment=False,limit=12)
            actual={c['id']:c for c in cards+market};expected={s['id']:s for s in packet['sources']}
            if actual.keys()!=expected.keys():raise ValueError('Candidate source IDs changed')
            for mid,card in actual.items():
                for field in ('description','email','country','institution_role'):
                    if card.get(field)!=expected[mid].get(field):raise ValueError('Source facts changed: '+mid+' '+field)
    return {'preflight_sources_verified':True,'cases':len(IDS),'arms':len(ARMS),'paid_calls':0}

def generate(paid):
    records=prep.read_archive(ROOT);previous=previous_portal(records)
    for n,cid in enumerate(IDS):
        order=ARMS if n%2==0 else tuple(reversed(ARMS))
        for arm in order:
            identifier=arm+'-'+cid;case=dict(read(DATA/'cases'/(cid+'.json')),id=identifier)
            arm_run=RUN/'workflow'/arm;workflow.RUN=arm_run
            pool=copy.deepcopy(read(DATA/'pools'/(cid+'.json')));pool['case']=case
            if arm=='candidate':pool['prepared']['intent']['user_request']=case['abstract']
            write(arm_run/'pools'/(identifier+'.json'),pool)
            write(arm_run/'labels'/(identifier+'.json'),read(DATA/'labels'/(cid+'.json')))
            if (arm_run/'outputs'/(identifier+'.json')).exists():continue
            app=workflow.WebApplication(arm_run/'app.db',arm_run/'app_state',profile='expanded');app.ledger=paid
            if arm=='previous':app.portal=previous(ROOT,app.state/'discovery')
            try:
                with patch.object(academic_matching,'retrieve',return_value=copy.deepcopy(pool['academic_retrieval'])):
                    out=workflow.run_case(case,app,paid)
                if paid.halt_reason:raise RuntimeError(paid.halt_reason)
                print(identifier,out['execution_status'],'cost',round(paid.summary()['estimated_known_cost_usd'],6),flush=True)
            finally:app.executor.shutdown(wait=True)

def samples():
    sender=read(DATA/'sender.json');prepared=[];task=[]
    for cid in IDS:
        case=read(DATA/'cases'/(cid+'.json'));labels=read(DATA/'labels'/(cid+'.json'))['labels']
        for arm in ARMS:
            identifier=arm+'-'+cid;folder=RUN/'workflow'/arm;workflow.RUN=folder
            path=folder/'outputs'/(identifier+'.json')
            if not path.exists():continue
            out=read(path);pool=read(folder/'pools'/(identifier+'.json'))
            task.append({'case_id':cid,'arm':arm,**workflow.mechanical(dict(case,id=identifier),out),'execution_status':out['execution_status']})
            for branch in ('academic','market'):
                prepared.append(prep.build_sample(case,out,pool,labels,branch,arm,sender_context=sender))
    write(DATA/'samples.json',prepared);write(RUN/'task_checks.json',task)
    inputs=prep.metric_inputs(prepared)
    for inp in inputs:
        inp['metric']='email_faithfulness' if inp['unit']=='email' else 'recommendation_faithfulness' if inp['metric']=='faithfulness' else 'context_precision_at_3' if 'context_precision' in inp['metric'] else inp['metric']
        if inp['metric']=='context_precision_at_3':inp['sample']['retrieved_contexts']=inp['sample']['retrieved_contexts'][:K]
        inp['id']='-'.join([inp['case_id'],inp['branch'],inp['arm'],inp['metric']])
    write(DATA/'ragas_inputs.json',inputs);return inputs

async def score(paid):
    from ragas.dataset_schema import SingleTurnSample
    llm,metric_list=ragas_adapter.metric_instances(paid);metrics={m.name:m for m in metric_list}
    units=samples();lookup={(u['case_id'],u['branch'],u['arm'],u['metric']):u for u in units}
    for name in ('recommendation_faithfulness','answer_relevancy','context_precision_at_3','email_faithfulness'):
        metric=metrics['faithfulness' if 'faithfulness' in name else 'llm_context_precision_without_reference' if name=='context_precision_at_3' else name];llm.stage=metric.name
        for n,cid in enumerate(IDS):
            for branch in ('academic','market'):
                for arm in (ARMS if n%2==0 else tuple(reversed(ARMS))):
                    u=lookup.get((cid,branch,arm,name))
                    if u is None:continue
                    path=RUN/'ragas'/(u['id']+'.json')
                    if path.exists():continue
                    record={k:v for k,v in u.items() if k!='sample'};record.update(value=None,error=None)
                    if u['applicable']:
                        paid.run_id='ragas:'+u['id'];first=len(paid.records())+1
                        try:
                            value=float(await metric.single_turn_ascore(SingleTurnSample(**u['sample']),timeout=240))
                            if not math.isfinite(value):raise ValueError('Non-finite RAGAS score')
                            record['value']=value
                        except Exception as error:
                            record['error']=type(error).__name__+': '+str(error)[:700]
                            write(path,record)
                            if paid.halt_reason:raise
                        record['provider_sequences']=list(range(first,len(paid.records())+1))
                    write(path,record);print(u['id'],record['value'],record['error'] or '',flush=True)


def report(paid=None):
    paid=paid or ledger();rows=[]
    units=read(DATA/'ragas_inputs.json') if (DATA/'ragas_inputs.json').exists() else []
    for u in units:
        path=RUN/'ragas'/(u['id']+'.json')
        rows.append(read(path) if path.exists() else {k:v for k,v in u.items() if k!='sample'}|{'value':None,'error':'Not executed'})
    paired={}
    for branch in ('academic','market'):
        paired[branch]={}
        for metric in ('recommendation_faithfulness','answer_relevancy','context_precision_at_3','email_faithfulness'):
            byarm={arm:{r['case_id']:r for r in rows if r['branch']==branch and r['metric']==metric and r['arm']==arm} for arm in ARMS}
            common=[cid for cid in IDS if all(cid in byarm[a] and byarm[a][cid]['value'] is not None for a in ARMS)]
            means={a:statistics.mean(byarm[a][cid]['value'] for cid in common) if common else None for a in ARMS}
            paired[branch][metric]={'paired_cases':common,'paired':len(common),'means':means,
                'candidate_minus_previous':means['candidate']-means['previous'] if common else None,
                'coverage':{a:{'scored':sum(r['value'] is not None for r in byarm[a].values()),'applicable':sum(r['applicable'] for r in byarm[a].values()),'errors_or_missing':sum(r['applicable'] and r['value'] is None for r in byarm[a].values())} for a in ARMS}}
    samples_data=read(DATA/'samples.json') if (DATA/'samples.json').exists() else [];task=read(RUN/'task_checks.json') if (RUN/'task_checks.json').exists() else []
    branches={}
    for arm in ARMS:
        branches[arm]={}
        for branch in ('academic','market'):
            s=[s for s in samples_data if s['arm']==arm and s['branch']==branch];required=[r for r in s if r['expected_behaviour']=='shortlist']
            branches[arm][branch]={'requested_shortlists':len(required),'source_supported_shortlists':sum(r['selection_metrics']['source_supported_shortlist'] for r in required),
                'email_and_draft':sum(r['public_email_and_draft'] for r in required),'supported_plus_email_and_draft':sum(r['selection_metrics']['source_supported_shortlist'] and r['public_email_and_draft'] for r in required),
                'expected_behaviour_passes':sum(t['component_success'][branch] for t in task if t['arm']==arm),'cases':sum(t['arm']==arm for t in task)}
    result={'created_at':workflow.now(),'scope':'Consumed four-request paired development pilot; no fresh final or production claim. No new overall strict judge.',
        'branches':branches,'ragas_paired':paired,'ragas_rows':rows,'task_checks':task,'ledger':paid.summary()}
    write(ROOT/'reports/branch_pilot.json',result)
    entries=[{'path':str(p.relative_to(RUN)),'data':read(p)} for p in sorted(RUN.rglob('*.json')) if 'app_state' not in p.parts and 'preflight' not in p.parts]
    archive=DATA/'evidence.jsonl.gz';archive.write_bytes(gzip.compress(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode(),mtime=0));write(DATA/'evidence_manifest.json',{'sha256':prep.sha(archive),'entries':len(entries),'contains_credentials':False})
    return result

async def run():
    checked();paid=ledger()
    try:
        generate(paid);await score(paid)
    finally:report(paid)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','preflight','run','report']);args=p.parse_args()
    if args.action=='freeze':print(json.dumps(freeze(),indent=2))
    elif args.action=='preflight':print(json.dumps(preflight(),indent=2))
    elif args.action=='run':asyncio.run(run())
    else:print(json.dumps(report(),indent=2))
