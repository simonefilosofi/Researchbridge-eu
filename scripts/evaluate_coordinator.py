"""Frozen selective-routing checks plus four scoped integration runs; not a superiority benchmark."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
try:
    from .coordinator import run_coordinator
except ImportError:
    from coordinator import run_coordinator
ROOT=Path(__file__).resolve().parent.parent
EXPECTED={'scientific':{'scientific'},'industry':{'industry'},'both':{'scientific','industry'},'clarification':set()}


def evaluate_case(case,phase='routing'):
    result=run_coordinator(case['request'],route_only=phase=='routing')
    counts=result['budget']['counts'];limits=result['budget']['limits']
    invoked={e['name'] for e in result['budget']['events'] if e['kind']=='delegations'}
    checks={'expected_route':result['route']==case['expected_route'],
            'within_shared_limits':all(counts[k]<=limits[k] for k in counts),
            'no_unrequested_delegations':invoked<=EXPECTED[case['expected_route']]}
    if phase=='integration':
        checks.update(expected_specialists_invoked=invoked==EXPECTED[case['expected_route']],
                      workflow_finished=result['status'] in ('completed','clarification'))
        if case['expected_route']=='both' and result['handoffs']:
            context=result['handoffs'][0]['context']
            checks['handoff_preserved']=result['specialists']['industry'].get('profile',{}).get('scientific_context')==context
    return {'case_id':case['id'],'expected_route':case['expected_route'],'checks':checks,'result':result,
            'independent_output_quality_review':'pending'}


def evaluate(specification,phase='routing'):
    runs=[evaluate_case(case,phase) for case in specification['cases'] if phase=='routing' or case['integration']]
    return {'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'phase':phase,
            'specification_sha256':hashlib.sha256(json.dumps(specification,sort_keys=True).encode()).hexdigest(),
            'notice':specification['notice'],'runs':runs,'mechanical_cases_passed':sum(all(r['checks'].values()) for r in runs),
            'interpretation':'Selective invocation and budget enforcement checks. No same-tools single-agent comparison or multi-agent superiority claim.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase',choices=('routing','integration'),default='routing')
    p.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/coordinator_cases.json')
    p.add_argument('--output',type=Path,default=ROOT/'runtime/coordinator_evaluation.json');a=p.parse_args()
    report=evaluate(json.loads(a.cases.read_text()),a.phase);a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(a.output),'phase':a.phase,'mechanical_cases_passed':report['mechanical_cases_passed'],
        'runs':[{'case':r['case_id'],'route':r['result']['route'],'status':r['result']['status'],'checks':r['checks']} for r in report['runs']]},indent=2))
    if any(r['result']['status'] in ('incomplete','partial') for r in report['runs']):p.exit(1,'Some coordinated runs did not complete; inspect preserved results.\n')


if __name__=='__main__':main()
