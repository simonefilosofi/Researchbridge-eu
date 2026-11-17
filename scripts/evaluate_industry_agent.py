"""Source-grounded industry-role smoke checks; no market-validation score."""
import argparse
import datetime as dt
import json
from pathlib import Path
try:
    from .industry_agent import run_industry_agent
    from .industry_knowledge import IndustryKnowledge
except ImportError:
    from industry_agent import run_industry_agent
    from industry_knowledge import IndustryKnowledge
ROOT=Path(__file__).resolve().parent.parent


def evaluate(specification):
    runs=[]
    for case in specification['cases']:
        investigation=run_industry_agent(case['task'],case['goal'],IndustryKnowledge())
        opportunities=(investigation.get('findings') or {}).get('opportunities',[])
        runs.append({'case_id':case['id'],'investigation':investigation,'checks':{
            'expected_status':investigation['status']==case['expected_status'],
            'correct_sector':bool(opportunities) and all(o['sector']==case['expected_sector'] for o in opportunities) if case['expected_status']=='hypotheses' else not opportunities,
            'demand_remains_unvalidated':all(o['demand_validated'] is False for o in opportunities),
            'problem_solution_constraint_evidence':bool(opportunities) and all(all(o['evidence'][k] for k in ('problem','solution','constraint')) for o in opportunities) if case['expected_status']=='hypotheses' else not opportunities},
            'independent_quality_review':'pending'})
    return {'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'notice':specification['notice'],'runs':runs,
            'mechanical_cases_passed':sum(all(r['checks'].values()) for r in runs)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/industry_cases.json')
    p.add_argument('--output',type=Path,default=ROOT/'runtime/industry_development_run.json');a=p.parse_args()
    report=evaluate(json.loads(a.cases.read_text()));a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(a.output),'mechanical_cases_passed':report['mechanical_cases_passed']},indent=2))
    if any(r['investigation']['status']=='incomplete' for r in report['runs']):p.exit(1,'Some investigations were incomplete.\n')


if __name__=='__main__':main()
