"""Run frozen explicit-profile acceptance cases; human/semantic scores remain separate."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
try:
    from .scientific_agent import AcademicTools, run_scientific_agent
except ImportError:
    from scientific_agent import AcademicTools, run_scientific_agent

ROOT=Path(__file__).resolve().parent.parent


def evaluate(specification):
    runs=[]
    for case in specification['cases']:
        investigation=run_scientific_agent('Investigate academic collaboration for the explicit profile.',
            AcademicTools(specification['mode'],as_of=specification['as_of']),profile=case['profile'])
        recommendations=(investigation.get('findings') or {}).get('recommendations',[])
        expected=[r for r in recommendations if r['project_id'] in case['expected_candidate_ids']]
        participant=case['documented_academic_participant']
        checks={'technical_completion':investigation['status']=='recommendations',
            'expected_candidate_returned':bool(expected),
            'expected_relationship':bool(expected) and all(r['relationship']==case['expected_relationship'] for r in expected),
            'documented_participant_returned':any(p['name']==participant['name'] and p['country']==participant['country']
                for r in expected for p in r['academic_participants']),
            'user_task_preserved':bool(recommendations) and all(r['user_contribution']['stated_research']==case['profile']['scientific_task'] for r in recommendations)}
        runs.append({'case_id':case['id'],'checks':checks,'investigation':investigation,
            'semantic_review':{key:'pending' for key in specification['rubric']},'independent_review':'pending'})
    return {'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'mode':specification['mode'],
        'as_of':specification['as_of'],'specification_sha256':hashlib.sha256(json.dumps(specification,sort_keys=True).encode()).hexdigest(),
        'notice':specification['purpose'],'runs':runs,
        'automated_checks_passed':sum(all(r['checks'].values()) for r in runs),
        'quality_gate':'Pending semantic and independent review; automated checks alone are not acceptance.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/scientific_acceptance_cases.json')
    parser.add_argument('--output',type=Path,default=ROOT/'runtime/scientific_acceptance_run.json')
    args=parser.parse_args();report=evaluate(json.loads(args.cases.read_text()))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'automated_checks_passed':report['automated_checks_passed'],
        'runs':[{'case':r['case_id'],'checks':r['checks'],'status':r['investigation']['status']} for r in report['runs']]},indent=2))
    if any(not r['checks']['technical_completion'] for r in report['runs']):parser.exit(1,'Some investigations did not complete; see report.\n')


if __name__=='__main__':main()
