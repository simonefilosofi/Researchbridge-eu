"""Paired academic email-filter experiment on unchanged, consumed source packets.

Fresh academic selection/drafts; market results/drafts held fixed in both arms.
All ten requests retained; eight required-introduction requests form readiness
 denominator. Two preselected cases repeat twice per arm. Separate $2 ceiling.
"""
import argparse,copy,csv,gzip,json,statistics
from pathlib import Path
from unittest.mock import patch
try:
    from . import evaluate_realistic_workflow as shared,evaluation_transport as transport
except ImportError:
    import evaluate_realistic_workflow as shared,evaluation_transport as transport
ROOT=shared.ROOT;RUN=ROOT/'runtime/contact_policy';DATA=ROOT/'data/contact_policy';ORIGINAL=ROOT/'runtime/outreach_readiness/evaluation'
POLICIES={'C':'research_leads','F':'outreach_ready'}

def bind():
    shared.RUN=RUN;shared.DATA=DATA;shared.JUDGES={'strong':shared.e.JUDGE};shared.bind()

def observations():
    cases=shared.read(ROOT/'data/outreach_readiness/cases.json')['cases'];rows=[]
    for case in cases:
        for arm in POLICIES:
            rows.append(dict(copy.deepcopy(case),id=case['id']+arm,original_id=case['id'],arm=arm,primary=True))
    for original in ('N02','N03'):
        case=next(c for c in cases if c['id']==original)
        for rep in (2,3):
            for arm in POLICIES:rows.append(dict(copy.deepcopy(case),id=original+f'R{rep}'+arm,original_id=original,arm=arm,primary=False))
    return rows

def ledger():
    transport.RATES[shared.e.JUDGE]={'input':2.5,'cached':.25,'output':15.};transport.RATES[shared.MINI]={'input':.75,'cached':.075,'output':4.5}
    transport.PRICING={'checked_at':'2026-11-22','sources':['https://developers.openai.com/api/docs/models/gpt-5.4','https://developers.openai.com/api/docs/models/gpt-5.4-mini'],'notice':'Standard token-rate estimates, not invoices. Separate $2 cap for contact-policy comparison; prior studies unchanged.'}
    shared.api.load_environment();provider=shared.api.request
    def retain(endpoint,payload,timeout=90):
        seq=len(list((RUN/'ledger').glob('*.json')));shared.write(RUN/'requests'/f'{seq:05d}.json',{'endpoint':endpoint,'payload':payload});response=provider(endpoint,payload,timeout=timeout);shared.write(RUN/'responses'/f'{seq:05d}.json',response);return response
    return transport.PaidLedger(RUN/'ledger',2.,retain)

def freeze():
    if (RUN/'freeze.json').exists():checked();return
    portal=shared.revised.RevisedDiscoveryPortal(ROOT,RUN/'validation')
    cases=observations()
    for case in cases:
        original=shared.read(ORIGINAL/'pools'/(case['original_id']+'.json'));prepared=copy.deepcopy(original['prepared']);prepared['contact_policy']=POLICIES[case['arm']]
        cards=shared.card_pool(portal,prepared,original['academic_retrieval']);sources=[shared.repair.packet(c) for c in cards]
        if shared.e.digest(sources)!=original['source_sha256']:raise ValueError('Canonical source pool changed; stop before spending: '+case['id'])
        shared.write(RUN/'pools'/(case['id']+'.json'),dict(original,case=case,prepared=prepared,sources=sources))
        labels=shared.read(ORIGINAL/'labels'/(case['original_id']+'.json'));shared.write(RUN/'labels'/(case['id']+'.json'),dict(labels,case_id=case['id'],source_sha256=original['source_sha256'],reused_exact_original_request_and_sources=True))
    shared.write(DATA/'cases.json',{'authorship':'Same previously consumed fictional requests, unchanged; this is development, not a new held-out final.','cases':cases})
    files=list((ROOT/'scripts').glob('*.py'))+[ROOT/'data/outreach_readiness/cases.json',ROOT/'data/academic_contact_entities.json',ROOT/'data/academic_contact_sources.json',ROOT/'data/workflow_repair/selected_configuration.json',DATA/'cases.json']
    protocol={'created_at':shared.e.now(),'hashes':{str(p.relative_to(ROOT)):shared.e.sha(p) for p in files},'arms':POLICIES,'cases':'All original ten requests unchanged. Eight required-introduction cases remain in denominator, even when no candidate survives. Forest N02 and coating N03 each repeat twice more in both arms; repeats never replace the primary result.','market_control':'Replay the exact original market matches, trace and market draft in BOTH arms. Scientific intent, complete source pool, original source labels, models and scoring fixed. Only eligibility of academic cards before assessment differs. Fresh academic assessor/verifier and academic model drafts run through real WebApplication jobs. Component-controlled experiment, not a new fully live end-to-end final.','filter':'Valid email with exact matching retained contact and HTTP(S) source. Filter before scientific assessment, never reward an address as relevance, no fallback to unreachable lead in filtered mode. Full database and unfiltered source pools retained.','grading':'Original pinned strong supplementary judge and unchanged rubric, anonymous answers without arm labels/source relevance grades. Same-model pre-answer source labels reused only for exactly identical requests and canonical source hashes. Appropriate clarifications/abstentions are evaluated but do not enter the eight-case outreach denominator.','order':'Alternate which arm runs first by primary case number; reverse review order within each pair. Repeats run C/F then F/C. No failed answer retries or favourable regrading.','default_gate':'Activate filtered mode by default only if primary academic source behaviour and strict task passes do not decrease, outreach readiness increases, all hard checks pass, and at least one extra outreach-ready outcome persists across all three runs of its repeated case. Otherwise retain it as an opt-in mode with research_leads as default.','budget_usd':2.,'limitations':'Small consumed synthetic set, one run per primary arm and limited repeats, source labels/judge share provider/model. Not independently authored requests, human expert adjudication, delivery verification, production reliability or proof of demand.'}
    shared.write(RUN/'freeze.json',protocol);shared.write(DATA/'protocol.json',protocol)

def checked():
    for name,h in shared.read(RUN/'freeze.json')['hashes'].items():
        if shared.e.sha(ROOT/name)!=h:raise ValueError('Frozen file changed: '+name)

def execute(case,app,l):
    path=RUN/'outputs'/(case['id']+'.json')
    if path.exists():return
    pool=shared.read(RUN/'pools'/(case['id']+'.json'));old=shared.read(ORIGINAL/'outputs'/(case['original_id']+'.json'));markets=[m for m in old['run']['matches'] if m['kind']=='market'];drafts={d['match_id']:d['result'] for d in old['drafts'] if d['kind']=='market'};actual=app.portal.draft
    def draft(data):
        if data['match_id'] in drafts:return copy.deepcopy(drafts[data['match_id']])
        return actual(data)
    with patch.object(shared.academic,'retrieve',return_value=copy.deepcopy(pool['academic_retrieval'])),patch.object(app.portal,'market_cards',return_value=(copy.deepcopy(markets),copy.deepcopy(old['run'].get('market_trace',{})))),patch.object(app.portal,'draft',side_effect=draft):shared.e.run_case(case,app,l)

def row(case):
    r=shared.row(case);r['strict_success']=r.pop('strict_joint_success');r['arm']=case['arm'];r['original_id']=case['original_id'];return r

def metrics(rows):
    requested=[r for r in rows if r['outreach_applicable']]
    return {'n':len(rows),'source_success':sum(r['source_success'] for r in rows),'strict_success':sum(r['strict_success'] for r in rows),'academic_source_behaviour':sum(r['component_success']['academic'] for r in rows),'market_source_behaviour':sum(r['component_success']['market'] for r in rows),'outreach_ready':sum(r['outreach_ready'] for r in requested),'outreach_denominator':len(requested),'all_hard_checks':sum(all(r['checks'].values()) for r in rows),'academic_drafts':sum(r['required_draft_ready'].get('academic',False) for r in rows),'required_academic_drafts':sum('academic' in r['required_draft_ready'] for r in rows),'median_answer_stage_seconds':statistics.median(r['answer_seconds'] for r in rows)}

def summary():
    checked();cases=observations();rows=[row(c) for c in cases];primary={arm:[r for r in rows if r['primary'] and r['arm']==arm] for arm in POLICIES};m={arm:metrics(v) for arm,v in primary.items()};stability=[]
    for cid in ('N02','N03'):
        byarm={arm:[r for r in rows if r['original_id']==cid and r['arm']==arm] for arm in POLICIES}
        stability.append({'original_id':cid,'arms':{arm:{'runs':len(v),'source_success':sum(r['source_success'] for r in v),'strict_success':sum(r['strict_success'] for r in v),'outreach_ready':sum(r['outreach_ready'] for r in v),'academic_drafts':sum(r['required_draft_ready'].get('academic',False) for r in v)} for arm,v in byarm.items()}})
    stable_gain=any(s['arms']['F']['outreach_ready']==3 and s['arms']['C']['outreach_ready']<3 for s in stability)
    gate=m['F']['academic_source_behaviour']>=m['C']['academic_source_behaviour'] and m['F']['strict_success']>=m['C']['strict_success'] and m['F']['outreach_ready']>m['C']['outreach_ready'] and m['F']['all_hard_checks']==10 and stable_gain
    result={'created_at':shared.e.now(),'primary':m,'stability':stability,'default_gate_met':gate,'rows':rows,'ledger':ledger().summary(),'scope':shared.read(DATA/'protocol.json')['limitations'],'historical_context':{'previous_fresh_workflow_strict':7,'previous_fresh_workflow_ready':4,'ready_denominator':8,'warning':'Current C is a new stochastic control rerun, not a replacement of the historical 7/10 and 4/8.'}}
    shared.write(ROOT/'reports/contact_policy_summary.json',result)
    with (ROOT/'reports/contact_policy_cases.csv').open('w',newline='') as f:
        fields=['case_id','original_id','arm','primary','source_success','strict_success','outreach_ready','draft_statuses'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:r[k] for k in fields} for r in rows)
    entries=[]
    for p in sorted(RUN.rglob('*.json')):
        rel=p.relative_to(RUN)
        if rel.parts[0] in ('app_state','validation'):continue
        entries.append({'path':str(rel),'data':shared.read(p)})
    for name in shared.read(DATA/'protocol.json')['hashes']:
        if name.endswith('.py') or name.endswith('.json'):entries.append({'path':'source_snapshot/'+name,'text':(ROOT/name).read_text()})
    entries.append({'path':'before/revised_discovery.py','text':(RUN/'before/revised_discovery.py').read_text()})
    archive=DATA/'evidence.jsonl.gz';archive.write_bytes(gzip.compress(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode(),mtime=0));shared.write(DATA/'evidence_manifest.json',{'entries':len(entries),'sha256':shared.e.sha(archive),'contains_authentication_headers_or_api_keys':False})
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))

def run():
    checked();l=ledger();app=shared.e.WebApplication(RUN/'app.db',RUN/'app_state',profile='expanded');app.ledger=l;cases=observations()
    # All historical request/source bindings are verified before any generation.
    for case in cases:
        p=shared.read(RUN/'pools'/(case['id']+'.json'));labels=shared.read(RUN/'labels'/(case['id']+'.json'));assert p['source_sha256']==labels['source_sha256']
    try:
        for i in range(0,len(cases),2):
            pair=cases[i:i+2]
            if i//2%2:pair=pair[::-1]
            for case in pair:execute(case,app,l)
    finally:app.executor.shutdown(wait=True)
    for i in range(0,len(cases),2):
        pair=cases[i:i+2]
        if not i//2%2:pair=pair[::-1]
        for case in pair:shared.grade(case,l,'strong')
    summary()

def main():
    bind();p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','run','summary']);a=p.parse_args();{'freeze':freeze,'run':run,'summary':summary}[a.action]()
if __name__=='__main__':main()
