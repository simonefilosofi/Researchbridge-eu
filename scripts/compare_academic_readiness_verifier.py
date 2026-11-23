"""Controlled post-final verifier ablation using the exact original Mini proposals.

The first selector output is replayed, not resampled; only verifier model changes.
This is development evidence and does not overwrite primary workflow outputs.
"""
import argparse,json,time
from unittest.mock import patch
try:
    from . import evaluate_outreach_readiness as study
except ImportError:
    import evaluate_outreach_readiness as study

def main(strong_selector=False):
    study.bind();study.checked();s=study.shared;l=s.ledger();portal=s.revised.RevisedDiscoveryPortal(study.ROOT,study.RUN/'verifier_comparison_portal');rows=[]
    for case in s.dataset()['cases']:
        cid=case['id'];path=study.RUN/('academic_both_comparison' if strong_selector else 'academic_verifier_comparison')/(cid+'.json')
        if path.exists():rows.append(s.read(path));continue
        pool=s.read(study.RUN/'pools'/(cid+'.json'));old=s.read(study.RUN/'outputs'/(cid+'.json'));intent=pool['prepared']['intent'];labels=s.read(study.RUN/'labels'/(cid+'.json'))['labels'];selection=(s.read(study.RUN/'academic_model_comparison'/(cid+'.json'))['trace'] if strong_selector else (old['run'].get('academic_trace') or {})).get('selection',{});cards=[] if intent['clarify'] else [c for c in s.card_pool(portal,pool['prepared'],pool['academic_retrieval']) if c['kind']=='academic'];original=s.api.structured_response;count=0
        def respond(*args,**kwargs):
            nonlocal count
            count+=1
            if count==1:return selection,{},s.academic.MODEL
            return original(*args,**kwargs)
        l.run_id=('academic_both_comparison:' if strong_selector else 'academic_verifier_comparison:')+cid;start=len(l.records());t=time.monotonic()
        with patch.object(s.api,'request',side_effect=l.request),patch.object(s.api,'structured_response',side_effect=respond),patch.object(s.academic,'MODEL',s.e.JUDGE):matches,trace=s.academic.assess(intent.get('academic_need',''),cards)
        positive=sum(labels[m['id']]['relevance']==2 for m in matches);expected=case['academic_expected'];success=intent['clarify'] if expected=='clarification' else not matches if expected=='abstain' else not matches or positive==len(matches) if expected=='optional' else bool(matches) and positive==len(matches)
        result={'case_id':cid,'mini_source_behaviour':s.e.mechanical(case,old)['component_success']['academic'],'strong_verifier_source_behaviour':bool(success),'matches':matches,'trace':trace,'selection_replayed_exactly':trace.get('selection',{})==selection,'selector_model':s.e.JUDGE if strong_selector else 'gpt-5.4-mini-2026-03-17','source_sha256':pool['source_sha256'],'estimated_incremental_cost_usd':sum(r['estimated_cost_usd'] for r in l.records()[start:]),'seconds':time.monotonic()-t};s.write(path,result);rows.append(result);print(cid,result['mini_source_behaviour'],'->',success,flush=True)
    result={'created_at':s.e.now(),'n':len(rows),'mini_source_behaviour':sum(r['mini_source_behaviour'] for r in rows),'strong_verifier_source_behaviour':sum(r['strong_verifier_source_behaviour'] for r in rows),'incremental_cost_usd':sum(r['estimated_incremental_cost_usd'] for r in rows),'rows':rows,'scope':'Post-final development comparison. Identical source packets and exact retained selector outputs; verifier model changed. Selector source is declared per row. Original pre-answer strong source labels; same-model correlation possible. Not a new independent final. All primary answers and grades preserved.','ledger_cumulative':l.summary()};s.write(study.ROOT/('reports/outreach_readiness_academic_both_comparison.json' if strong_selector else 'reports/outreach_readiness_academic_verifier_comparison.json'),result);print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--strong-selector',action='store_true');args=parser.parse_args();main(args.strong_selector)
