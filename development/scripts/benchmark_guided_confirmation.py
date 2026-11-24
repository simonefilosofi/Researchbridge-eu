"""V3 confirmatory evaluation: stronger needs planner and isolated research writer.

Same verified workflow and V1 strict rubric. V2 final results are retained;
new source-informed cases are fixed before this revision's development outputs.
All provider usage shares V2's existing cumulative $3 ledger.
"""
import argparse,copy,difflib,json,math
from pathlib import Path
from unittest.mock import patch
try:
    from . import benchmark_guided_market as v
except ImportError:
    import benchmark_guided_market as v
ROOT=v.ROOT;RUN=ROOT/'runtime/market_benchmark_v3';DATA=ROOT/'data/market_benchmark_v3';SHARED=ROOT/'runtime/market_benchmark_v2';ORIGINAL_LEDGER=v.ledger

def ledger():
    with patch.object(v,'RUN',SHARED):return ORIGINAL_LEDGER()
def bind():
    v.RUN=RUN;v.DATA=DATA;v.ledger=ledger;v.bind();v.old.ARMS=('specialists',)
def freeze():
    if (RUN/'freeze.json').exists():v.old.checked();return
    protocol=copy.deepcopy(v.read(SHARED/'freeze.json'))
    files=['scripts/benchmark_guided_confirmation.py','scripts/guided_market.py','scripts/guided_discovery.py','scripts/guided_market_cache.py','scripts/benchmark_market.py','data/market_benchmark_v3/development_cases.json','data/market_benchmark_v3/final_cases.json','data/market/guided_market_index_manifest.json','data/market/expanded_matching_entities.jsonl.gz','data/market/expanded_matching_sources.jsonl.gz']
    protocol.update(version=3,created_at=v.old.now(),hashes={p:v.sha(ROOT/p) for p in files},generator='Planner/selector/verifier/project-summary writer: '+v.market.MATCHER,arms={'specialists':'Previously selected verified workflow; stronger needs planner, organisation-blind project-summary writer, evidence-bound questions.'},selection_rule='Keep verified workflow preselected; confirm development reaches 8/10 before fresh final execution. No post-final architecture switch.',scope='Market matching and reviewed draft quality only; academic branch not executed/scored.',final_policy='U01-U10 fixed before V3 inference changes. Five typical, three edge, two attacks; assistant-authored/source-informed, not blind human tests.',prior_result='V2 selected verified workflow scored 7/10 on final; selector ablation 8/10. Both retained. U cases are fresh; T cases consumed.',draft_change='Project-summary writer sees only research text, never company evidence. Literal company evidence and one conditional fit question are inserted separately.')
    v.write(RUN/'freeze.json',protocol);v.write(DATA/'protocol.json',protocol)
def literal_label(label,source):
    raw=label['source_excerpt'];parts=[raw.strip(),raw.strip().strip('"“”')]
    import re
    parts+=re.split(r'\n\n|\.\.\.|…|(?<=[.!?])\s+',raw)
    exact=[p.strip().strip('"“”') for p in parts if len(p.strip())>=20 and p.strip().strip('"“”') in source]
    if not exact:
        block=difflib.SequenceMatcher(None,raw,source,autojunk=False).find_longest_match();fragment=source[block.b:block.b+block.size].strip()
        if len(fragment)>=80 and len(fragment.split())>=10:exact=[fragment]
    if label['relevance']==2 and not exact:raise ValueError('Positive source label requires manual excerpt inspection; no retry.')
    return dict(label,source_excerpt_original=raw,source_excerpt=max(exact,key=len) if exact else raw,excerpt_exact=bool(exact))
def label(split):
    v.old.checked();l=ledger()
    for case in v.old.cases(split):
        cid=case['id'];path=RUN/'qrels'/(cid+'.json')
        if path.exists():continue
        packet=v.read(RUN/'pools'/(cid+'.json'));pool={m['id']:m for m in packet['pool']['matches']};labels=[];new=[]
        if split=='development':
            prior=case['prior_case_id'];oldpool={m['id']:m for m in v.read(SHARED/'pools'/(prior+'.json'))['pool']['matches']};oldlabels={x['id']:x for x in v.read(SHARED/'qrels'/(prior+'.json'))['labels']}
        else:oldpool={};oldlabels={}
        for mid,m in pool.items():
            if mid in oldlabels and oldpool[mid]['description']==m['description']:labels.append(copy.deepcopy(oldlabels[mid]))
            else:new.append(v.source_packet(m))
        reused=len(labels)
        if new:
            l.run_id='labels:'+cid
            existing=[r for r in l.records() if r.get('run_id')==l.run_id]
            if existing:
                if any(r['status']!='completed' for r in existing):raise ValueError('Uncertain request; do not retry.')
                response=v.read(RUN/'responses'/f"{existing[0]['sequence']:05d}.json");answer=json.loads(''.join(c.get('text','') for i in response['output'] for c in i.get('content',[]) if c['type']=='output_text'))
            else:
                with patch.object(v.api,'request',side_effect=l.request):answer,usage,model=v.api.structured_response([{'role':'system','content':v.old.LABEL_PROMPT},{'role':'user','content':json.dumps({'request':case,'evidence':new},ensure_ascii=False)}],v.old.label_schema([m['id'] for m in new]),v.JUDGE,max_output_tokens=1700,timeout=60)
            if sorted(x['id'] for x in answer['labels'])!=sorted(x['id'] for x in new):raise ValueError('Incomplete labels.')
            labels.extend(literal_label(x,pool[x['id']]['description']) for x in answer['labels'])
        v.write(path,{'case_id':cid,'labels':labels,'evidence_sha256':packet['pool_sha256'],'reviewer':v.JUDGE,'human_ground_truth':False,'created_at':v.old.now(),'reused_source_labels':reused,'new_source_labels':len(new),'reuse_policy':'Unchanged development request + identical organisation ID and description. Preserve first source relevance; new candidates labelled before outputs.'});print('labelled',cid,flush=True)
def grade(case,l):
    cid=case['id'];path=RUN/'grades'/(cid+'.json')
    if path.exists():return
    out=v.read(RUN/'outputs'/(cid+'-specialists.json'));pool=v.read(RUN/'pools'/(cid+'.json'));sources=[v.source_packet(m) for m in pool['pool']['matches']]
    content={'request':case,'sources':sources,'answers':[{'answer':'A',**v.public_answer(out)}],'ai_answer_aliases':['A'],'rubric_dimensions':v.old.DIMENSIONS}
    l.run_id='judge:'+cid
    with patch.object(v.api,'request',side_effect=l.request):answer,usage,model=v.api.structured_response([{'role':'system','content':v.old.GRADE_PROMPT+' This confirmatory pass has one anonymous answer. Apply exactly the same rubric. There is no pairwise comparison; return tie as preferred_ai_answer.'},{'role':'user','content':json.dumps(content,ensure_ascii=False)}],v.old.grade_schema(['A'],[m['id'] for m in sources],{'A':out},['A']),v.JUDGE,max_output_tokens=1000,timeout=60)
    g=answer['grades']['A'];has_matches=bool(out['matches']);has_draft=bool(out.get('draft'));na={d for d in v.old.DIMENSIONS if d=='email_specificity' and not has_draft or d in ('answer_fidelity','contact_suitability') and not has_matches}
    if any((g['scores'][d]['score'] is None)!=(d in na) for d in v.old.DIMENSIONS):raise ValueError('Judge violated NA policy.')
    visible=json.dumps(v.public_answer(out),ensure_ascii=False);generated=' '.join(m.get('reason','')+' '+m.get('next_step','') for m in out['matches'])+' '+(out.get('draft') or {}).get('subject','')+' '+(out.get('draft') or {}).get('body','')
    g['needs_adjudication']=any(not c['exact_answer_quote'].strip() or c['exact_answer_quote'].strip().strip('"“”') not in generated and c['exact_answer_quote'].strip() not in visible for c in g['critical_claims']) or bool(g['critical_claims'] and g['scores']['answer_fidelity']['score']==2)
    scores=[x['score'] for x in g['scores'].values() if x['score'] is not None];mean=sum(scores)/len(scores)
    g.update(mean_applicable=mean,acceptable=bool(not g['needs_adjudication'] and g['scores']['task_fit']['score']>=1 and min(scores)>0 and mean>=1.5 and not g['critical_claims']))
    v.write(path,{'status':'graded','case_id':cid,'grades':{'specialists':g},'reviewer':v.JUDGE,'human_validation':False,'cost':v.old.record_cost(l,l.run_id)});print('graded',cid,flush=True)
def execute(split):
    v.old.checked();l=ledger()
    if split=='final' and not (RUN/'selection.json').exists():raise ValueError('Freeze development gate first.')
    if not all((RUN/'qrels'/(c['id']+'.json')).exists() for c in v.old.cases(split)):raise ValueError('Label all sources first.')
    for case in v.old.cases(split):v.run_arm(case,'specialists',l);grade(case,l)
    with patch.object(v.old,'ROOT',RUN/'report_stage'):result=v.old.summarise(split,l)
    v.write(ROOT/'reports'/('market_benchmark_v3_'+split+'.json'),result);return result
def select():
    v.old.checked();d=v.read(RUN/'development_summary.json')
    if d['summary']['specialists']['joint_success']<8:raise ValueError('Development gate not met; final must remain untouched.')
    if any((RUN/'outputs').glob('U*.json')) and not (RUN/'selection.json').exists():raise ValueError('Final was already consumed.')
    if not (RUN/'selection.json').exists():v.write(RUN/'selection.json',{'selected_architecture':'specialists','created_at':v.old.now(),'development_summary_sha256':v.sha(RUN/'development_summary.json'),'final_outputs_exist':False,'rule':'Previously selected verified workflow retained; development gate >=8/10 before confirmation.'})
    v.write(DATA/'selection.json',v.read(RUN/'selection.json'))
def main():
    bind();p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','prepare','label','execute','select']);p.add_argument('--split',choices=['development','final'],default='development');a=p.parse_args()
    if a.action=='freeze':freeze()
    elif a.action=='prepare':v.prepare(a.split)
    elif a.action=='label':label(a.split)
    elif a.action=='execute':execute(a.split)
    else:select()
    print(json.dumps({'action':a.action,'status':'completed','ledger':ledger().summary()},indent=2))
if __name__=='__main__':main()
