"""Fresh contact-aware release evaluation; retain every previous benchmark.

Ten synthetic cases, paired BM25 baseline, calibrated strong supplementary judge.
Three preselected stability groups and a separate clarification follow-up. $3 cap.
"""
import argparse,csv,gzip,json,sqlite3,statistics
from pathlib import Path
try:
    from . import evaluate_realistic_workflow as shared
except ImportError:
    import evaluate_realistic_workflow as shared
ROOT=shared.ROOT;RUN=ROOT/'runtime/outreach_readiness/evaluation';DATA=ROOT/'data/outreach_readiness'

def bind():
    shared.RUN=RUN;shared.DATA=DATA;shared.JUDGES={'strong':shared.e.JUDGE};shared.bind();shared.repair.RUN=RUN

def freeze():
    if (RUN/'freeze.json').exists():checked();return
    files=list((ROOT/'scripts').glob('*.py'))+list((ROOT/'web').glob('*.*'))+[DATA/'cases.json',DATA/'contact_evidence.jsonl.gz',ROOT/'data/academic_contact_entities.json',ROOT/'data/academic_contact_sources.json',ROOT/'data/workflow_repair/selected_configuration.json',ROOT/'data/release/academic_assets_manifest.json',ROOT/'data/market/guided_market_index_manifest.json',ROOT/'reports/realistic_evaluation_reviewer_diagnostic.json']
    protocol={'created_at':shared.e.now(),'hashes':{str(p.relative_to(ROOT)):shared.e.sha(p) for p in files if p.is_file()},'cases':'10 new fictional requests fixed before acquisition: 5 typical, 3 edge, 2 attacks. Six repeat runs + one prewritten follow-up separate. No independently recruited researchers. Same five technical themes, assistant-authored convenience sample informed by known product scope.','changes':'Nine sourced institutional routes, actually usable consortium member routing, public-contact availability as tie-breaker only after scientific relevance, purpose-specific investment/validation questions. No document embeddings, encoder weights, scientific retrieval method or market corpus changes.','reviewer_selection':{'model':shared.e.JUDGE,'chosen_before_new_acquisition':True,'existing_six_stipulated_controls':{'strong_correct':6,'mini_correct':3,'mini_faithful_controls_rejected':3},'rule':'Use the strong reviewer that passed the six explicitly faithful/unfaithful controls. Mini excluded before new outputs, not removed after seeing new results. Preserve original 1/10 dual-review study. Small synthetic calibration is not human expert validation; strong previously made a question-category error too.'},'scoring':'UNCHANGED source behaviour and strong single-answer 0/1/2 rubric: all hard checks, expected academic+market behaviour, >=1 source relevance-2 match and returned precision>=2/3; all applicable judge scores >0, mean>=1.5, no critical claims or invalid literal claim quote. Missing-email dimensions null. Strict success requires source and strong judge; NOT dual-review success. Outreach readiness additionally needs every requested public recipient and draft.','baseline':'Same planner intent, corpus, contact enrichment, hard constraints and email writer; BM25, first eligible item, no model assessor/verifier. System-level comparison, not agent-count ablation or frontier-assistant comparison.','source_labelling':'All current and baseline source pools labelled by strong model before any answers. Only acquisition packets replayed into real production backend jobs; no generated answer replay. Strong also labels sources, so systematic correlated errors remain possible.','scope':'Source-supported potential introductions, public institutional routing and human-reviewed drafts; no proof of current activity, PI identity, email deliverability, interest, funding, demand or human time saved. No mail client or sending.','api_ceiling_usd':3.,'stability':'N01 N03 N04 independently replan/retrieve/select/draft three times each. Original primary answers remain unchanged.','failure_policy':'No replacement, favourable regrading, target-driven case changes or tuning after this freeze. Later changes require fresh cases. Before/after legacy contact regression is development evidence, not held-out quality.'}
    shared.write(RUN/'freeze.json',protocol);shared.write(DATA/'protocol.json',protocol)

def checked():
    for name,sha in shared.read(RUN/'freeze.json')['hashes'].items():
        if shared.e.sha(ROOT/name)!=sha:raise ValueError('Frozen file changed: '+name)

def row(case,baseline=False):
    r=shared.row(case,baseline);r['strict_success']=r.pop('strict_joint_success');return r

def metrics(rows):
    applicable=[r for r in rows if r['outreach_applicable']]
    return {'n':len(rows),'source_success':sum(r['source_success'] for r in rows),'judge_acceptable':sum(r['reviewer_acceptable']['strong'] for r in rows),'strict_success':sum(r['strict_success'] for r in rows),'all_hard_checks':sum(all(r['checks'].values()) for r in rows),'academic_behaviour':sum(r['component_success']['academic'] for r in rows),'market_behaviour':sum(r['component_success']['market'] for r in rows),'outreach_ready':sum(r['outreach_ready'] for r in applicable),'outreach_denominator':len(applicable),'draft_coverage':{kind:{'drafted':sum(r['required_draft_ready'].get(kind,False) for r in rows),'required':sum(kind in r['required_draft_ready'] for r in rows)} for kind in ('academic','market')},'median_answer_seconds':statistics.median(r['answer_seconds'] for r in rows),'median_shared_acquisition_seconds':statistics.median(r['shared_acquisition_seconds'] for r in rows)}

def report():
    checked();d=shared.dataset();current=[row(c) for c in d['cases']];baseline=[row(c,True) for c in d['cases']];repeat=[row(c) for c in d['repeats']];follow=row(d['followup']);stability=[]
    for cid in ('N01','N03','N04'):
        rows=[r for r in current+repeat if r['case_id'] in (cid,cid+'R2',cid+'R3')];sets=[set(r['match_ids']) for r in rows];j=[len(a&b)/len(a|b) if a|b else 1 for i,a in enumerate(sets) for b in sets[i+1:]]
        stability.append({'case_id':cid,'runs':3,'source_success':sum(r['source_success'] for r in rows),'strict_success':sum(r['strict_success'] for r in rows),'outreach_ready':sum(r['outreach_ready'] for r in rows),'hard_checks':sum(all(r['checks'].values()) for r in rows),'identical_match_sets':all(s==sets[0] for s in sets),'mean_pairwise_jaccard':statistics.mean(j)})
    jobs={}
    with sqlite3.connect(RUN/'app.db') as db:
        for rid,kind,raw in db.execute('SELECT id,kind,input_json FROM runs'):
            parts=json.loads(raw).get('request_id','').split('-')
            if len(parts)>2 and parts[0]=='complete':jobs[rid]={'case_id':parts[1],'kind':kind}
    l=shared.ledger();records=l.records();lastlabel=max(shared.read(RUN/'labels'/(c['id']+'.json'))['created_at'] for c in shared.observations());first=min(r['started_at'] for r in records if r['run_id'] in jobs);assert lastlabel<first
    for r in current+baseline+repeat+[follow]:
        charges=[x for x in records if jobs.get(x['run_id'],{}).get('case_id')==r['case_id']];r.update(incremental_application_cost_usd=sum(x['estimated_cost_usd'] for x in charges),model_turns=sum(x['endpoint']=='responses' for x in charges))
    result={'created_at':shared.e.now(),'current':metrics(current),'keyword_baseline':metrics(baseline),'paired_strict':{'current_only':sum(a['strict_success'] and not b['strict_success'] for a,b in zip(current,baseline)),'baseline_only':sum(b['strict_success'] and not a['strict_success'] for a,b in zip(current,baseline))},'current_rows':current,'baseline_rows':baseline,'repeat_rows':repeat,'stability':stability,'followup':follow,'source_labels_before_answers':True,'ledger':l.summary(),'reviewer':shared.e.JUDGE,'scope':'Fresh assistant-authored synthetic convenience sample. Single calibrated model review + same-model pre-answer source labels, not human ground truth or population reliability. Previous and current scores are not directly comparable: different cases and reviewer aggregation.'}
    shared.write(ROOT/'reports/outreach_readiness_summary.json',result)
    with (ROOT/'reports/outreach_readiness_cases.csv').open('w',newline='') as f:
        fields=['case_id','arm','source_success','strict_success','outreach_applicable','outreach_ready','draft_statuses','incremental_application_cost_usd','model_turns'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:r[k] for k in fields} for r in current+baseline+repeat+[follow])
    archive=[{'path':'job_bindings.json','data':jobs}]
    for p in sorted(RUN.rglob('*.json')):
        rel=p.relative_to(RUN)
        if rel.parts[0] in ('app_state','preparation'):continue
        archive.append({'path':str(rel),'data':shared.read(p)})
    for name in shared.read(RUN/'freeze.json')['hashes']:
        p=ROOT/name
        if p.suffix in ('.py','.html','.css','.js','.json'):archive.append({'path':'source_snapshot/'+name,'text':p.read_text()})
    for p in sorted((ROOT/'runtime/outreach_readiness/before').glob('*')):
        if p.is_file():archive.append({'path':'before/'+p.name,'text':p.read_text()})
    path=DATA/'evidence.jsonl.gz';path.write_bytes(gzip.compress(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in archive).encode(),mtime=0));shared.write(DATA/'evidence_manifest.json',{'entries':len(archive),'sha256':shared.e.sha(path),'contains_headers_or_api_keys':False});shared.write(DATA/'consumption.json',{'created_at':shared.e.now(),'primary_cases':[c['id'] for c in d['cases']],'preserve_all_first_answers':True,'fresh_cases_required_for_later_tuning':True})
    print(json.dumps({k:result[k] for k in ('current','keyword_baseline','paired_strict','stability','ledger')},indent=2))

def run():
    checked();l=shared.ledger();portal=shared.revised.RevisedDiscoveryPortal(ROOT,RUN/'preparation')
    for c in shared.observations():shared.acquire(c,l,portal);shared.label(c,l)
    app=shared.e.WebApplication(RUN/'app.db',RUN/'app_state',profile='expanded');app.ledger=l
    try:
        for c in shared.observations():
            shared.execute(c,app,l)
            if c['primary']:shared.execute(c,app,l,True)
    finally:app.executor.shutdown(wait=True)
    for c in shared.observations():
        shared.grade(c,l,'strong')
        if c['primary']:
            b=dict(c,id=c['id']+'B');shared.grade(b,l,'strong')
    report()

def main():
    bind();p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','run','report']);a=p.parse_args();{'freeze':freeze,'run':run,'report':report}[a.action]()
if __name__=='__main__':main()
