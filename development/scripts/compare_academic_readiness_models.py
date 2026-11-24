"""Post-final development comparison; preserve the fresh workflow's 7/10 result.

Only scientific selector model changes; same source pools, Mini verifier, labels.
This is component-level development evidence, not a new independent final test.
"""
import json,time
from unittest.mock import patch
try:
    from . import evaluate_outreach_readiness as study
except ImportError:
    import evaluate_outreach_readiness as study

def main():
    study.bind();study.checked();s=study.shared;l=s.ledger();portal=s.revised.RevisedDiscoveryPortal(study.ROOT,study.RUN/'academic_comparison_portal');rows=[]
    for case in s.dataset()['cases']:
        cid=case['id'];path=study.RUN/'academic_model_comparison'/(cid+'.json')
        if path.exists():rows.append(s.read(path));continue
        pool=s.read(study.RUN/'pools'/(cid+'.json'));intent=pool['prepared']['intent'];labels=s.read(study.RUN/'labels'/(cid+'.json'))['labels'];old=s.read(study.RUN/'outputs'/(cid+'.json'));old_pass=s.e.mechanical(case,old)['component_success']['academic'];start=len(l.records());t=time.monotonic()
        cards=[] if intent['clarify'] else s.card_pool(portal,pool['prepared'],pool['academic_retrieval']);cards=[c for c in cards if c['kind']=='academic'];l.run_id='academic_model_comparison:'+cid
        with patch.object(s.api,'request',side_effect=l.request):matches,trace=s.academic.assess(intent.get('academic_need',''),cards,model=s.e.JUDGE)
        positive=sum(labels[m['id']]['relevance']==2 for m in matches);expected=case['academic_expected'];success=intent['clarify'] if expected=='clarification' else not matches if expected=='abstain' else not matches or positive==len(matches) if expected=='optional' else bool(matches) and positive==len(matches)
        result={'case_id':cid,'mini_source_behaviour':old_pass,'strong_source_behaviour':bool(success),'matches':matches,'trace':trace,'source_sha256':pool['source_sha256'],'seconds':time.monotonic()-t,'estimated_incremental_cost_usd':sum(r['estimated_cost_usd'] for r in l.records()[start:]),'selector':s.e.JUDGE,'verifier':s.academic.MODEL,'primary_outputs_replaced':False};s.write(path,result);rows.append(result);print(cid,old_pass,'->',success,flush=True)
    result={'created_at':s.e.now(),'n':len(rows),'mini_source_behaviour':sum(r['mini_source_behaviour'] for r in rows),'strong_source_behaviour':sum(r['strong_source_behaviour'] for r in rows),'incremental_cost_usd':sum(r['estimated_incremental_cost_usd'] for r in rows),'rows':rows,'scope':'Post-final development comparison on identical frozen acquisition packets and original source labels. Same Mini verifier and fixed code-supplied claims. Strong also provided the labels; correlated-model bias possible. No independent human ground truth or new held-out final. Does not replace original 7/10 workflow result.','ledger_cumulative':l.summary()};s.write(study.ROOT/'reports/outreach_readiness_academic_model_comparison.json',result);print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
if __name__=='__main__':main()
