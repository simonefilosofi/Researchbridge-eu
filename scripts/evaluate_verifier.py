"""Evaluate source-bound labels and selected real proposals; no second model judge."""
import argparse
import datetime as dt
import json
from pathlib import Path
try:
    from .verify_proposal import run_verifier, packet_from_run, verification_is_current
except ImportError:
    from verify_proposal import run_verifier, packet_from_run, verification_is_current
ROOT=Path(__file__).resolve().parent.parent


def evaluate_case(case):
    report=run_verifier(case['packet']);actual={r['claim_id']:r['status'] for r in report.get('checks') or []}
    expected=case.get('expected_statuses',{})
    return {'case_id':case['id'],'report':report,'expected_statuses':expected,
        'matching_reference_labels':sum(actual.get(i)==status for i,status in expected.items()),
        'reference_claims':len(expected),'current_source_binding':verification_is_current(report,case['packet']),
        'outreach_remains_unauthorised':report['outreach_authorised'] is False,'independent_review':'pending'}


def selected_cases(path):
    previous=json.loads(Path(path).read_text());run=next(r['result'] for r in previous['runs'] if r['case_id']=='C03')
    return [{'id':'selected_'+role,'packet':packet_from_run(run,role),'expected_statuses':{}} for role in ('scientific','industry')]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/verification_cases.json')
    p.add_argument('--selected-run-report',type=Path,default=ROOT/'reports/coordinator_integration.json')
    p.add_argument('--output',type=Path,default=ROOT/'runtime/verification_evaluation.json');a=p.parse_args()
    specification=json.loads(a.cases.read_text());cases=specification['cases']+selected_cases(a.selected_run_report)
    runs=[evaluate_case(case) for case in cases]
    report={'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'notice':specification['notice'],'runs':runs,
        'matching_reference_labels':sum(r['matching_reference_labels'] for r in runs),'reference_claims':sum(r['reference_claims'] for r in runs)}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(a.output),'matching_reference_labels':report['matching_reference_labels'],'reference_claims':report['reference_claims']},indent=2))
    if any(r['report']['status']!='completed' for r in runs):p.exit(1,'Some verification runs did not complete.\n')


if __name__=='__main__':main()
