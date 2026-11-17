"""Review historical outputs and replay recorded requests. No paid transport or held-out cases."""
import argparse
from contextlib import closing, contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3
from unittest.mock import patch
import urllib.request

try:
    from . import coordinator,openai_client
    from .evaluation_runner import normalise,export_review
    from .refresh_data import write_json
except ImportError:
    import coordinator,openai_client
    from evaluation_runner import normalise,export_review
    from refresh_data import write_json

ROOT=Path(__file__).resolve().parent.parent
DIMENSIONS=('task_fit','evidence_support','citation_quality','actionability','uncertainty','clarification_or_abstention')


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def read(path):return json.loads(Path(path).read_text())


@contextmanager
def no_network():
    with patch.object(urllib.request.OpenerDirector,'open',side_effect=AssertionError('Offline assessment forbids all HTTP.')):
        yield


class ExactReplay:
    """No synthetic completion or live fallback when historical requests do not match."""
    def __init__(self,directory,case):
        self.responses={};self.calls=[]
        for path in sorted(Path(directory).glob(case+'-*.json')):
            if path.name.endswith('-response.json'):continue
            response_path=path.with_name(path.stem+'-response.json')
            if not response_path.is_file():continue
            request=read(path);response=read(response_path)
            endpoint='embeddings' if '-embeddings-' in path.name else 'responses'
            key=digest({'endpoint':endpoint,'request':request})
            if key in self.responses and self.responses[key]['response']!=response:
                raise ValueError('Ambiguous historical responses for an identical request; no selection by quality is permitted.')
            self.responses[key]={'response':response,'recording':path.name}

    def request(self,endpoint,payload,timeout=25):
        key=digest({'endpoint':endpoint,'request':payload})
        if key not in self.responses:raise RuntimeError('No exact recorded request match; replay stops without a network fallback.')
        stored=self.responses[key];self.calls.append({'endpoint':endpoint,'request_sha256':key,
            'recording':stored['recording'],'historical_usage':stored['response'].get('usage')})
        return stored['response']


def historical_records():
    records=[];cases=[]
    science=read(ROOT/'data/evaluation/scientific_acceptance_cases.json')
    industries=read(ROOT/'data/evaluation/industry_cases.json')
    coordinator_cases=read(ROOT/'data/evaluation/coordinator_cases.json')
    specs={c['id']:c for collection in (science,industries,coordinator_cases) for c in collection['cases']}
    for filename,kind in [('scientific_acceptance.json','historical_scientific'),('industry_development.json','historical_industry'),('coordinator_integration.json','historical_coordinator')]:
        source=ROOT/'reports'/filename;document=read(source)
        for row in document['runs']:
            identifier=row['case_id'];spec=specs[identifier]
            if kind=='historical_coordinator':
                result=row['result'];request=spec['request'];representation='original_request'
            else:
                original=row['investigation'];role='scientific' if kind=='historical_scientific' else 'industry'
                findings=original.get('findings')
                result={'status':original['status'],'findings':{role:findings},'intake':original.get('assessment') or original.get('profile') or {}}
                request=json.dumps({'explicit_profile':spec['profile']} if role=='scientific' else {'scientific_task':spec['task'],'industry_goal':spec['goal']},ensure_ascii=False)
                representation='original_explicit_fields_rendered_as_JSON_not_a_new_model_prompt'
            records.append({'case_id':identifier,'arm':kind,'normalised':normalise(result),
                'historical_report':str(source.relative_to(ROOT)),'saved_row_sha256':digest(row),
                'request_representation':representation,'human_quality':'independent_review_pending'})
            cases.append({'id':identifier,'request':request})
    return records,cases


def citation_audit(record,db,industry):
    science=[];commercial=[];participants=[]
    for lead in record['normalised']['scientific_recommendations']:
        identifier=lead['project_id'];row=db.execute('SELECT objective,updated_at FROM projects WHERE project_id=?',(identifier,)).fetchone()
        for ref in lead['evidence']:
            science.append({'project_id':identifier,'sentence_id':ref['sentence_id'],
                'quote_matches_retained_objective':bool(row and ref['quote'] in row[0]),
                'source_reference_matches_entity':ref['passage_id']=='project:'+identifier+':objective',
                'source_date_matches':bool(row and ref['source_updated_at']==row[1])})
        membership={tuple(r) for r in db.execute('SELECT name,country,role FROM participations WHERE project_id=?',(identifier,))}
        for person in lead.get('academic_participants',[]):
            participants.append({'project_id':identifier,'name':person['name'],
                'membership_evidenced':(person['name'],person['country'],person['role']) in membership,
                'notice':'Participation only; not ownership, availability or a named researcher.'})
    types={'problem':'industry_problem','solution':'existing_solution','constraint':'adoption_constraint','organisation':'organisation'}
    for proposal in record['normalised']['industry_opportunities']:
        for group,refs in proposal['evidence'].items():
            for ref in refs:
                canonical=industry.get(ref['id'])
                commercial.append({'id':ref['id'],'retained_note_matches':bool(canonical and canonical['text']==ref['text'] and canonical['content_sha256']==ref['content_sha256']),
                    'role_type_matches':bool(canonical and canonical['entity_type']==types[group]),
                    'representation':'Curated attributed paraphrase, not original publisher wording.'})
    return {'scientific_citations':science,'industry_citations':commercial,'participants':participants,
        'notice':'Mechanical reference consistency only; it does not establish that every rationale/claim is supported or that sources are current.'}


def grade_historical(records,grades_path):
    spec=read(grades_path);grades={r['case_id']:r for r in spec['reviews']}
    if set(grades)!={r['case_id'] for r in records}:raise ValueError('Grade set must cover historical records exactly, with no final-case rows.')
    result=[]
    for record in records:
        grade=grades[record['case_id']]
        if set(grade['scores'])!=set(DIMENSIONS):raise ValueError('Incorrect rubric dimensions.')
        scores=list(grade['scores'].values())
        if any(v is not None and (type(v) is not int or v not in (0,1,2)) for v in scores):raise ValueError('Score must be 0, 1, 2 or null/NA.')
        if any(grade['scores'][d] is None and not grade.get('na_reasons',{}).get(d) for d in DIMENSIONS):
            raise ValueError('Each NA score needs a reason.')
        applicable=[v for v in scores if v is not None]
        result.append(dict(grade,mean_applicable_score=round(sum(applicable)/len(applicable),3),
            historical_report=record['historical_report'],saved_row_sha256=record['saved_row_sha256'],
            independent_acceptability=None,primary_benchmark_result=False))
    return {'reviewer':spec['reviewer'],'independent':False,'method':spec['method'],'reviews':result,
        'notice':'Retrospective assistant self-review after seeing the outputs, not blinded independent grading, final acceptance or a causal architecture comparison. No overall accuracy percentage is reported.'}


def replay_coordinator():
    specification=read(ROOT/'data/evaluation/coordinator_cases.json')
    inputs={c['id']:c['request'] for c in specification['cases']}
    old=read(ROOT/'reports/coordinator_integration.json');rows=[]
    for saved in old['runs']:
        case=saved['case_id'];replay=ExactReplay(ROOT/'runtime/coordinator_api_replay',case)
        with no_network(),patch.object(openai_client,'request',side_effect=replay.request):
            result=coordinator.run_coordinator(inputs[case])
        original=saved['result']
        actual=normalise(result);expected=normalise(original)
        rows.append({'case_id':case,'matches_saved_user_facing_output':actual==expected,
            'route_matches_saved':result['route']==original['route'],
            'budget_counts_match_saved':result['budget']['counts']==original['budget']['counts'],
            'actual_status':result['status'],'saved_status':original['status'],
            'recorded_requests_reused':len(replay.calls),'calls':replay.calls,
            'failure':result.get('error'),'elapsed_replay_processing_seconds':result['budget']['elapsed_seconds']})
    return {'scope':'Exact historical A1 transport replay, not fresh generation or an A0/A1 comparison.',
        'checks_passed':sum(r['matches_saved_user_facing_output'] and r['route_matches_saved'] and r['budget_counts_match_saved'] for r in rows),
        'cases':len(rows),'runs':rows,'new_paid_calls':0,'live_latency_measured':False,
        'notice':'Provider usage belongs to original calls. Only local processing was performed now; no live fallback or changed-request substitution.'}


def build_assessment(output,grades_path,replay=True):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with no_network():
        records,cases=historical_records()
        industry={r['id']:r for r in read(ROOT/'data/industry_evidence.json')['records']}
        with closing(sqlite3.connect((ROOT/'runtime/researchbridge.db').resolve().as_uri()+'?mode=ro',uri=True)) as db:
            audits=[{'case_id':r['case_id'],**citation_audit(r,db,industry)} for r in records]
            ids=sorted({p['project_id'] for r in records for p in r['normalised']['scientific_recommendations']})
            sources=[]
            for identifier in ids:
                row=db.execute('SELECT title,objective,updated_at,source_url FROM projects WHERE project_id=?',(identifier,)).fetchone()
                sources.append({'id':'project:'+identifier+':objective','title':row[0],'text':row[1],'updated_at':row[2],'source_url':row[3],
                    'interpretation':'Retained project objective states plans; current outputs, access and willingness remain unverified.',
                    'academic_participants':[dict(zip(('name','country','role'),r)) for r in db.execute("SELECT DISTINCT name,country,role FROM participations WHERE project_id=? AND activity_type='HES'",(identifier,))]})
            sources.extend(industry.values())
        self_review=grade_historical(records,grades_path)
        export_review(records,cases,output)
        replay_report=replay_coordinator() if replay else {'status':'not_requested','new_paid_calls':0}
    summary={'scope':'Historical outputs and offline controls only; no current development/final model comparison.',
        'historical_outputs':len(records),'assistant_reviews':len(self_review['reviews']),
        'scientific_quote_occurrences':sum(len(a['scientific_citations']) for a in audits),
        'matching_scientific_quote_occurrences':sum(c['quote_matches_retained_objective'] and c['source_reference_matches_entity'] and c['source_date_matches'] for a in audits for c in a['scientific_citations']),
        'industry_citation_occurrences':sum(len(a['industry_citations']) for a in audits),
        'matching_industry_citation_occurrences':sum(c['retained_note_matches'] and c['role_type_matches'] for a in audits for c in a['industry_citations']),
        'independent_review':'pending','new_paid_generation_calls':0,'new_embedding_calls':0,'heldout_cases_executed':0,
        'reference_warning':'Exact citations do not imply sufficient citation coverage or factuality of generated interpretations.',
        'replay_checks':{k:v for k,v in replay_report.items() if k!='runs'},
        'priority_findings':['C02 is an in-scope evidence-selection failure despite mechanically valid completion.','A01/C01/C03 need tighter citations for central methodological claims.','A03/A05 should check prerequisites before implying use of planned software/frameworks.','I01 should ask about adoption rather than predict a named company would consider integration.','Selected-proposal verification needs to distinguish factual support from proposing an activity.'],
        'allowed_conclusion':'The controls work on these records, but content/decision usefulness still has identifiable gaps. No agent architecture winner can be inferred.'}
    write_json(output/'source_review_bundle.json',{'notice':'Public retained objectives and attributed industry notes only. No live refresh, private research, email or application history. Not proof of world truth.','sources':sources})
    write_json(output/'historical_citation_audit.json',{'records':audits})
    write_json(output/'assistant_historical_review.json',self_review)
    write_json(output/'historical_replay_checks.json',replay_report)
    write_json(output/'offline_summary.json',summary)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'runtime/offline_review_v1')
    parser.add_argument('--grades',type=Path,default=ROOT/'data/evaluation/historical_review_v1.json')
    parser.add_argument('--skip-replay',action='store_true',help='Assemble grading/audits only if local API recordings are not provisioned.')
    args=parser.parse_args()
    try:print(json.dumps(build_assessment(args.output,args.grades,not args.skip_replay),indent=2))
    except (ValueError,RuntimeError,OSError,KeyError,sqlite3.Error) as error:parser.exit(1,'Offline assessment failed: '+str(error)+'\n')


if __name__=='__main__':main()
