"""Isolate workflow changes using the previous experiment's unchanged retrieval contexts."""
import argparse
import datetime as dt
import json
from pathlib import Path
try:
    from .research_workflow import assess_request, select_leads
except ImportError:
    from research_workflow import assess_request, select_leads

ROOT=Path(__file__).resolve().parent.parent


def evaluate(cases,baseline):
    results=[]
    for case in cases['cases']:
        try:
            assessment=assess_request(case['scenario'])
        except (ValueError,RuntimeError,OSError,KeyError) as error:
            results.append({'case_id':case['id'],'status':'failed','error':str(error)});continue
        prior=[r for r in baseline['runs'] if r['case_id']==case['id']]
        for old in prior:
            result={'case_id':case['id'],'method':old['method'],'assessment':assessment,
                    'context':old['context'],'expected_candidate_ids':case['expected_candidate_ids']}
            try:
                if assessment['status']=='clarification':
                    result.update(status='clarification',generation=None,
                                  expected_behaviour_pass=case['kind']=='clarification')
                else:
                    generated=select_leads(assessment,old['context']);answer=generated['answer']
                    ids=[r['project_id'] for r in answer['recommendations']]
                    result.update(status=answer['status'],generation=generated,
                        expected_behaviour_pass=(case['kind']!='clarification' and any(i in ids for i in case['expected_candidate_ids'])),
                        human_claim_support_review='pending')
            except (ValueError,RuntimeError,OSError,KeyError) as error:
                result.update(status='failed',error=str(error),expected_behaviour_pass=False)
            results.append(result)
    return {'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),
            'corpus_fingerprint':baseline['corpus_fingerprint'],'runs':results,
            'notice':'Same cheap model and frozen retrieval contexts as the previous generation experiment. Assessment is run once per case and shared across methods. Tests workflow/selection only, not new query retrieval. Development cases reused for debugging; no generalisation or superiority claim.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/development_cases.json')
    parser.add_argument('--baseline',type=Path,default=ROOT/'reports/rag_pilot_evaluation.json')
    parser.add_argument('--output',type=Path,default=ROOT/'reports/research_workflow_evaluation.json')
    args=parser.parse_args()
    report=evaluate(json.loads(args.cases.read_text()),json.loads(args.baseline.read_text()))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'runs':[{k:r.get(k) for k in ('case_id','method','status','expected_behaviour_pass','error')} for r in report['runs']]},indent=2))
    if any(r['status']=='failed' for r in report['runs']):parser.exit(1,'Some runs failed; see saved report.\n')


if __name__=='__main__':
    main()
