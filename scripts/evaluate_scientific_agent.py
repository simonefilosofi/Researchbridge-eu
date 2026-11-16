"""Development smoke evaluation of the bounded scientific investigator; not an L4 benchmark."""
import argparse
import datetime as dt
import json
from pathlib import Path
try:
    from .scientific_agent import AcademicTools, run_scientific_agent
except ImportError:
    from scientific_agent import AcademicTools, run_scientific_agent

ROOT=Path(__file__).resolve().parent.parent


def evaluate(cases):
    runs=[]
    for case in cases['cases']+[dict(cases['cases'][0],id='T01_explicit_profile')]:
        modes=['pilot_semantic']+(['catalogue_bm25'] if case['id']=='T02' else [])
        for mode in modes:
            profile={'scientific_task':'Interpretable MRI segmentation of paediatric brain tumours','wanted_contribution':'Comparable scientific work at European universities'} if case['id']=='T01_explicit_profile' else None
            investigation=run_scientific_agent(case['scenario'],AcademicTools(mode,as_of=cases['as_of']),profile=profile)
            recs=(investigation.get('findings') or {}).get('recommendations',[])
            ids=[r['project_id'] for r in recs]
            expected=case['kind']=='clarification'
            runs.append({'case_id':case['id'],'mode':mode,'investigation':investigation,
                'expected_candidate_returned':any(i in ids for i in case['expected_candidate_ids']) if not expected else None,
                'clarification_check':investigation['status']=='clarification' if expected else None,
                'relationship_check':all(r['relationship']==case['objective'] for r in recs if r['project_id'] in case['expected_candidate_ids']) if not expected and any(i in ids for i in case['expected_candidate_ids']) else None,
                'independent_factual_support_review':'pending'})
    return {'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'as_of':cases['as_of'],'runs':runs,
            'notice':'Reused synthetic development cases. Different corpus/method coverage for the additional broad-catalogue smoke run; not a controlled retriever or agent superiority comparison. Tool traces and exact quotes do not establish factual support or collaborator availability.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases',type=Path,default=ROOT/'data/evaluation/development_cases.json')
    parser.add_argument('--output',type=Path,default=ROOT/'reports/scientific_agent_development.json')
    args=parser.parse_args();report=evaluate(json.loads(args.cases.read_text()))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(args.output),'runs':[{'case':r['case_id'],'mode':r['mode'],
        'status':r['investigation']['status'],'expected_candidate_returned':r['expected_candidate_returned'],
        'clarification_check':r['clarification_check'],'relationship_check':r['relationship_check']} for r in report['runs']]},indent=2))
    if any(r['investigation']['status']=='incomplete' for r in report['runs']):parser.exit(1,'Some investigations were incomplete; inspect traces.\n')


if __name__=='__main__':main()
