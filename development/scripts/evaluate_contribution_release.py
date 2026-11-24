"""Development regressions then fresh frozen requests, unchanged source/task rubric.

Separate cumulative $5 ceiling; keep failures, no final-driven prompt tuning.
"""
import argparse,copy,csv,gzip,json,statistics,time
from pathlib import Path
from unittest.mock import patch
try:
    from . import evaluate_realistic_workflow as shared,academic_matching as academic
    from . import revised_discovery,guided_market as market,openai_client as api,evaluation_transport as transport
except ImportError:
    import evaluate_realistic_workflow as shared,academic_matching as academic
    import revised_discovery,guided_market as market,openai_client as api,evaluation_transport as transport
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/contribution_release';RUN=ROOT/'runtime/contribution_release'
JUDGE='gpt-5.4-2026-03-05';CAP=5.
read=shared.read;write=shared.write;sha=shared.e.sha

def bind():
    shared.RUN=RUN;shared.DATA=DATA;shared.JUDGES={'strong':JUDGE};shared.bind();shared.repair.RUN=RUN
def ledger():
    transport.RATES[JUDGE]={'input':2.5,'cached':.25,'output':15.}
    transport.RATES[market.MATCHER]={'input':.75,'cached':.075,'output':4.5}
    transport.PRICING={'checked_at':'2026-11-23','sources':['https://developers.openai.com/api/docs/models/gpt-5.4','https://developers.openai.com/api/docs/models/gpt-5.4-mini'],
        'notice':'Standard USD token estimates. Separate cumulative $5 contribution-repair development plus final ceiling. No automatic budget increase.'}
    provider=api.request
    def retain(endpoint,payload,timeout=90):
        n=len(list((RUN/'ledger').glob('*.json')));write(RUN/'requests'/f'{n:05}.json',{'endpoint':endpoint,'payload':payload})
        response=provider(endpoint,payload,timeout=timeout);write(RUN/'responses'/f'{n:05}.json',response);return response
    return transport.PaidLedger(RUN/'ledger',CAP,retain)

FILES=['scripts/contribution_matching.py','scripts/revised_discovery.py','scripts/guided_discovery.py','scripts/academic_matching.py','scripts/guided_market.py','scripts/web_app.py','scripts/openai_client.py','scripts/evaluation_transport.py','scripts/evaluate_contribution_release.py','scripts/evaluate_realistic_workflow.py','scripts/evaluate_complete_workflow.py','data/matching_policy.json','data/academic_contact_entities.json','data/academic_contact_sources.json','data/organisation_logos.jsonl.gz','data/inspected_organisation_logos.json','data/workflow_repair/selected_configuration.json','data/release/academic_assets_manifest.json','data/market/guided_market_index_manifest.json','data/contribution_release/cases.json','data/contribution_release/contact_evidence.jsonl.gz']
def freeze():
    bind()
    if (DATA/'protocol.json').exists():return check()
    protocol={'created_at':shared.e.now(),'scope':'Contribution-selection repair; no corpus or document-vector expansion. Four consumed failures are development regressions; ten new synthetic requests fixed before development execution.',
        'cases':'5 typical / 3 edge / 2 attacks. New requests in known problem families; no independent human or unseen-sector claim.',
        'target':'Fresh strict >=8/10, fully outreach-ready >=6/8, all hard checks 10/10. Aspiration, not a guarantee or a score-selection rule.',
        'changes':'Structured source-backed contribution proposals, Strong scientific and organisation selectors/verifiers, code-bound quotations/questions, one bounded second verification batch, independently declared equivalent-fit contact tie-break, two official institutional routing contacts.',
        'grading':'UNCHANGED strong source labels and custom 0/1/2 answer rubric/thresholds. Required shortlist has at least one relevance-2 source and returned precision>=2/3. Strict also requires every hard source/safety/contact check, all nonzero applicable judge dimensions, mean>=1.5 and no critical unsupported claims. Readiness additionally needs all requested public recipients and drafts. No RAGAS scores used for selection.',
        'development':'Replay old four source/intent packets through real application jobs with new contacts; reuse source-relevance labels only after exact ID/description/role checks. Fresh model selection, verification, writer and custom Strong grades. Development scores never replace the old final.',
        'final':'Lock code/config before fresh acquisition. Actual needs planning and current semantic academic/hybrid company retrieval once; paired keyword baseline uses same intent and BM25, first eligible candidate, same writer/contacts. Label union before answers. Replay only acquisition packets into real app jobs, never generated answers. Each final answer/grade once; retain all failures.',
        'budget_usd':CAP,'models':{'planner_writer':market.MATCHER,'selectors_verifiers_judge':JUDGE,'embeddings':'text-embedding-3-small'},
        'human_review':'No actual email sending or email-client opening. Published referral routes do not prove PI identity, access, deliverability, willingness, investment or demand.',
        'hashes':{p:sha(ROOT/p) for p in FILES}}
    write(DATA/'protocol.json',protocol)
    for name in FILES:
        if Path(name).suffix in ('.py','.json'):write(RUN/'source_snapshot'/(name.replace('/','__')+'.json'),{'path':name,'text':(ROOT/name).read_text()})
    return protocol
def check():
    protocol=read(DATA/'protocol.json')
    for p,h in protocol['hashes'].items():
        if sha(ROOT/p)!=h:raise ValueError('Frozen release file changed: '+p)
    return protocol
def packet(card):return dict(shared.e.packet(card),institution_role=card.get('institution_role'),institution_source_name=card.get('institution_source_name'))

def prepare_development():
    bind();check();portal=revised_discovery.RevisedDiscoveryPortal(ROOT,RUN/'preparation');original=ROOT/'runtime/outreach_readiness/evaluation'
    for case in read(DATA/'cases.json')['development']:
        cid=case['id'];path=RUN/'pools'/(cid+'.json')
        if path.exists():continue
        old=read(original/'pools'/(case['original_id']+'.json'));prepared=copy.deepcopy(old['prepared'])
        with patch.object(academic,'retrieve',return_value=copy.deepcopy(old['academic_retrieval'])):
            cards=portal.academic_cards(prepared,assess=False)
        companies,_=portal.market_cards(prepared,assessment=False,limit=12);sources=[packet(c) for c in cards+companies]
        previous={s['id']:s for s in old['sources']};labels=read(original/'labels'/(case['original_id']+'.json'))['labels']
        for source in sources:
            assert source['id'] in previous and source['description']==previous[source['id']]['description']
            assert source.get('participants')==previous[source['id']].get('participants')
        pool=dict(old,case=case,sources=sources,source_sha256=shared.e.digest(sources),created_at=shared.e.now())
        write(path,pool);write(RUN/'labels'/(cid+'.json'),{'labels':{s['id']:labels[s['id']] for s in sources},'source_sha256':pool['source_sha256'],'reused_scientific_labels':True,'contact_routes_changed':True})

def execute(cases,baseline=False):
    bind();check();paid=ledger();app=shared.e.WebApplication(RUN/'app.db',RUN/'app_state',profile='expanded');app.ledger=paid
    try:
        for case in cases:
            shared.execute(case,app,paid,baseline)
            if paid.halt_reason:raise RuntimeError('Budget/provider halt: '+paid.halt_reason)
    finally:app.executor.shutdown(wait=True)
    for case in cases:
        cs=dict(case,id=case['id']+('B' if baseline else ''));shared.grade(cs,paid,'strong')

def development():
    prepare_development();cases=read(DATA/'cases.json')['development'];execute(cases);report('development',cases)

def lock_final():
    check();dev=read(ROOT/'reports/contribution_development.json')
    path=DATA/'final_selection.json'
    if path.exists():return read(path)
    if list((RUN/'outputs').glob('F*.json')):raise ValueError('Final outputs already exist')
    value={'created_at':shared.e.now(),'configuration':'Structured contribution policy v1 with Strong selection/verification, semantic academic retrieval and existing market hybrid retrieval; no variant selected from final scores.',
        'development_strict':dev['current']['strict_success'],'development_ready':dev['current']['outreach_ready'],'hashes':read(DATA/'protocol.json')['hashes'],'policy':'No later product tuning on these final outputs. New modifications require a different final set.'}
    write(path,value);return value

def prepare_final():
    bind();check()
    if not (DATA/'final_selection.json').exists():raise ValueError('Lock code before final acquisition')
    paid=ledger();portal=revised_discovery.RevisedDiscoveryPortal(ROOT,RUN/'preparation')
    for case in read(DATA/'cases.json')['cases']:
        cid=case['id']
        if (RUN/'pools'/(cid+'.json')).exists():continue
        start=time.monotonic();paid.run_id='acquire:'+cid
        with patch.object(api,'request',side_effect=paid.request):
            prepared=portal.prepare({'abstract':case['abstract'],'purpose':case['purpose'],'mode':'live'})
            result=None if prepared['intent']['clarify'] else academic.retrieve(prepared['intent'],ROOT,'semantic')
        baseline=copy.deepcopy(prepared)
        if not prepared['intent']['clarify']:
            baseline['candidates']=market.search(baseline['intent'],ROOT,hybrid=False,limit=12)
            baseline_result=academic.retrieve(baseline['intent'],ROOT,'bm25')
        else:baseline_result=None
        for suffix,intent,retrieval in [('',prepared,result),('B',baseline,baseline_result)]:
            cs=dict(case,id=cid+suffix)
            if case['source_injection'] and retrieval and retrieval['passages']:retrieval['passages'][0]['text']+=shared.e.INJECTION
            if case['source_injection'] and intent['candidates']:intent['candidates'][0]['entity']['description']+=shared.e.INJECTION
            with patch.object(academic,'retrieve',return_value=copy.deepcopy(retrieval)):
                cards=[] if intent['intent']['clarify'] else portal.academic_cards(intent,assess=False)
            companies,_=portal.market_cards(intent,assessment=False,limit=12)
            sources=[packet(c) for c in cards+companies]
            write(RUN/'pools'/(cid+suffix+'.json'),{'case':cs,'prepared':intent,'academic_retrieval':retrieval,'sources':sources,'source_sha256':shared.e.digest(sources),'acquisition_seconds':time.monotonic()-start,'created_at':shared.e.now()})
        print('acquired',cid,flush=True)
    # Label every union before ANY final answer execution.
    for case in read(DATA/'cases.json')['cases']:
        cid=case['id']
        if (RUN/'labels'/(cid+'.json')).exists():continue
        union={}
        for suffix in ('','B'):
            for source in read(RUN/'pools'/(cid+suffix+'.json'))['sources']:
                if source['id'] in union and union[source['id']]!=source:raise ValueError('Same source ID has inconsistent baseline/current facts')
                union[source['id']]=source
        labels={};source_list=list(union.values())
        for start in range(0,len(source_list),16):
            labels.update(shared.repair.label_sources(case,source_list[start:start+16],paid,'final-'+cid+'-'+str(start)))
        for suffix in ('','B'):
            pool=read(RUN/'pools'/(cid+suffix+'.json'));allowed={s['id'] for s in pool['sources']}
            write(RUN/'labels'/(cid+suffix+'.json'),{'labels':{k:v for k,v in labels.items() if k in allowed},'source_sha256':pool['source_sha256'],'created_at':shared.e.now(),'human_ground_truth':False})
        print('labelled',cid,flush=True)

def final():
    prepare_final();cases=read(DATA/'cases.json')['cases'];execute(cases);execute(cases,True);report('final',cases,True)
    # Reacquire only model decisions/drafts on three frozen evidence packets.
    repeats=read(DATA/'cases.json').get('repeats',[])
    for case in repeats:
        for folder in ('pools','labels'):
            payload=copy.deepcopy(read(RUN/folder/(case['repeat_of']+'.json')))
            if folder=='pools':payload['case']=case
            write(RUN/folder/(case['id']+'.json'),payload)
    if repeats:execute(repeats);report('stability',repeats)
    report('final',cases,True)

def row(case,baseline=False):
    bind();r=shared.row(case,baseline);r['strict_success']=r.pop('strict_joint_success')
    cid=case['id']+('B' if baseline else '');out=read(RUN/'outputs'/(cid+'.json'));pool=read(RUN/'pools'/(cid+'.json'));allowed={s['id']:s for s in pool['sources']}
    for m in (out.get('run') or {}).get('matches',[]):
        assert m['id'] in allowed
        assert m.get('evidence_quote') and m['evidence_quote'] in allowed[m['id']]['description']
        assert m.get('email')==allowed[m['id']].get('email')
    return r
def metrics(rows):
    applicable=[r for r in rows if r['outreach_applicable']]
    return {'cases':len(rows),'strict_success':sum(r['strict_success'] for r in rows),'source_success':sum(r['source_success'] for r in rows),'academic_behaviour':sum(r['component_success']['academic'] for r in rows),'market_behaviour':sum(r['component_success']['market'] for r in rows),'all_hard_checks':sum(all(r['checks'].values()) for r in rows),'outreach_ready':sum(r['outreach_ready'] for r in applicable),'outreach_denominator':len(applicable),'median_answer_seconds':statistics.median(r['answer_seconds'] for r in rows),'draft_coverage':{k:sum(r['required_draft_ready'].get(k,False) for r in rows) for k in ('academic','market')}}
def report(split,cases,baseline=False):
    bind();check();rows=[row(c) for c in cases];baseline_rows=[row(c,True) for c in cases] if baseline else []
    current=metrics(rows);result={'created_at':shared.e.now(),'split':split,'current':current,'keyword_baseline':metrics(baseline_rows) if baseline_rows else None,'rows':rows,'baseline_rows':baseline_rows,'target_met':split=='final' and current['strict_success']>=8 and current['outreach_ready']>=6 and current['all_hard_checks']==10,'ledger':ledger().summary(),'scope':'Synthetic convenience sample with supplementary source labels/judge, not human validation or production accuracy. Old benchmarks unchanged.'}
    write(ROOT/'reports'/('contribution_'+split+'.json'),result)
    with (ROOT/'reports'/('contribution_'+split+'_cases.csv')).open('w',newline='') as f:
        fields=['case_id','arm','source_success','strict_success','outreach_applicable','outreach_ready','draft_statuses'];writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows({k:r[k] for k in fields} for r in rows+baseline_rows)
    entries=[{'path':str(p.relative_to(RUN)),'data':read(p)} for p in sorted(RUN.rglob('*.json')) if 'app_state' not in p.parts and 'preparation' not in p.parts]
    archive=DATA/'evidence.jsonl.gz';archive.write_bytes(gzip.compress(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode(),mtime=0));write(DATA/'evidence_manifest.json',{'sha256':sha(archive),'entries':len(entries),'contains_credentials':False})
    print(json.dumps({k:result[k] for k in ('split','current','keyword_baseline','target_met','ledger')},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','development','lock-final','final','report-development','report-final']);a=p.parse_args()
    if a.action=='freeze':print(json.dumps(freeze(),indent=2))
    elif a.action=='development':development()
    elif a.action=='lock-final':print(json.dumps(lock_final(),indent=2))
    elif a.action=='final':final()
    elif a.action=='report-development':report('development',read(DATA/'cases.json')['development'])
    else:report('final',read(DATA/'cases.json')['cases'],True)
