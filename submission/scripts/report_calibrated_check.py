"""Reconstruct fresh-case source checks, reviews and actual RAGAS without API calls."""
import ast,gzip,hashlib,json,sqlite3,statistics
from pathlib import Path
try:
    from . import report_branch_pilot as util
except ImportError:
    import report_branch_pilot as util
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/calibrated_check';RUN=ROOT/'runtime/calibrated_check'
read=util.read;write=util.write

def audit(persist=True):
    protocol=read(DATA/'protocol.json');summary=read(ROOT/'reports/calibrated_check.json');meta=read(DATA/'evidence_manifest.json');blob=(DATA/'evidence.jsonl.gz').read_bytes();assert hashlib.sha256(blob).hexdigest()==meta['sha256']
    entries=[json.loads(x) for x in gzip.decompress(blob).decode().splitlines()];assert len(entries)==meta['entries'];records={e['path']:e['data'] for e in entries}
    for name,digest in protocol['hashes'].items():
        if Path(name).suffix in ('.py','.json'):assert hashlib.sha256(records['source_snapshot/'+name.replace('/','__')+'.json']['text'].encode()).hexdigest()==digest
    ls=sorted((r for k,r in records.items() if k.startswith('ledger/')),key=lambda r:r['sequence']);groups={};cost=0
    for l in ls:
        assert l['status']=='completed','Do not conceal uncertain provider usage'
        seq=f"{l['sequence']:05}.json";request=records['requests/'+seq];response=records['responses/'+seq]
        assert hashlib.sha256(json.dumps(request['payload'],sort_keys=True).encode()).hexdigest()==l['request_sha256'];assert response['usage']==l['usage']
        actual=util.estimate(l);assert abs(actual-l['estimated_cost_usd'])<1e-10 and actual<=l['reserved_usd'];cost+=actual
        groups.setdefault(l['run_id'],[]).append((l,request['payload'],response))
    assert abs(cost-summary['ledger']['estimated_known_cost_usd'])<1e-10 and cost<=protocol['budget_usd']==.69
    assert protocol['parent_combined_cost_usd']==read(ROOT/'reports/duplicate_regression.json')['combined_cost_usd'];combined=cost+protocol['parent_combined_cost_usd'];assert combined<=2
    source=records['source_snapshot/scripts__evaluate_complete_workflow.py.json']['text'];nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='mechanical'];assert len(nodes)==1
    base=Path('/saved');ns={'RUN':base,'read':lambda path:records[str(path.relative_to(base))]};exec(compile(ast.Module(body=nodes,type_ignores=[]),'<frozen checks>','exec'),ns)
    original=read(DATA/'cases.json')['cases'];resolved=read(DATA/'resolved_cases.json');checks=[];details=[];binding_count=0;reviews=[];samples=read(DATA/'samples.json')
    for case in resolved:
        cid=case['id'];pool=records['pools/'+cid+'.json'];labels=records['labels/'+cid+'.json'];out=records['outputs/'+cid+'.json'];assert labels['source_sha256']==pool['source_sha256']==out['source_sha256']
        assert hashlib.sha256(json.dumps(pool['sources'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()==pool['source_sha256']
        labelled={}
        for key,calls in groups.items():
            if key.startswith('labels:'+cid+':'):
                for l,p,response in calls:labelled.update(util.content(response)['labels'])
        assert labelled==labels['labels']
        initial=next(c for c in original if c['id']==cid)
        if initial['market_expected']=='conditional':
            ids={s['id'] for s in pool['sources'] if s['kind']=='market'};expected='shortlist' if any(labels['labels'][mid]['relevance']==2 for mid in ids) else 'abstain';assert case['market_expected']==expected
        else:assert case['market_expected']==initial['market_expected']
        assert case['academic_expected']==initial['academic_expected']
        computed=ns['mechanical'](case,out);stored=next(t for t in summary['task_checks'] if t['case_id']==cid)
        for key in computed:assert computed[key]==stored[key]
        checks.append(computed);allowed={s['id']:s for s in pool['sources']};run=out.get('run') or {}
        for m in run.get('matches',[]):
            s=allowed[m['id']];assert m['evidence_quote'] in s['description'];assert m.get('email')==s.get('email') and m['country']==s['country'];binding_count+=1
        for d in out['drafts']:
            m=next(m for m in run['matches'] if m['id']==d['match_id']);result=d['result']
            if result['status']=='drafted':assert result['recipient']==m['email'] and m['evidence_quote'] in result['body']
        review=records['reviews/'+cid+'.json'];reviews.append(review)
        if review['status']=='reviewed':
            raw=util.content(groups['review:'+cid][0][2])
            for key in ('research_context_correct','recipient_supported','attribution_correct','critical_claims','reason'):assert review[key]==raw[key]
            invalid=any(not c['exact_body_quote'] or not any(c['exact_body_quote'] in d['result'].get('body','') for d in out['drafts']) for c in review['critical_claims'])
            acceptable=all(review[k] for k in ('research_context_correct','recipient_supported','attribution_correct')) and not review['critical_claims'] and not invalid
            assert acceptable==review['acceptable'] and invalid==review['invalid_critical_quote']
        for branch in ('academic','market'):
            sample=next(s for s in samples if s['case_id']==cid and s['branch']==branch);expected=case[branch+'_expected'];drafted=sample['public_email_and_draft'];fit=sample['selection_metrics']['source_supported_shortlist']
            details.append({'case_id':cid,'branch':branch,'expected':expected,'source_control_pass':computed['component_success'][branch],'source_supported_shortlist':fit,'public_email_and_draft':drafted,'required_ready':fit and drafted if expected=='shortlist' else None,'returned_ids':sample['returned_ids'],'excluded_pre_assessment':pool['excluded_before_assessment'] if branch=='academic' else [],'status':run.get('component_status',{}).get(branch)})
    # Preserve actual model job timing, excluding researcher-facing user state from the archive.
    if (RUN/'app.db').exists():
        with sqlite3.connect((RUN/'app.db').resolve().as_uri()+'?mode=ro',uri=True) as db:
            bindings={rid:{'kind':kind,'created_at':created,'request_id':json.loads(encoded).get('request_id')} for rid,kind,encoded,created in db.execute('SELECT id,kind,input_json,created_at FROM runs')}
        if persist:write(DATA/'job_bindings.json',bindings)
    else:bindings=read(DATA/'job_bindings.json')
    first=min(l['started_at'] for l in ls if l['run_id'] in bindings)
    latest=max(records['labels/'+c['id']+'.json']['created_at'] for c in resolved);assert latest<first and protocol['created_at']<min(l['started_at'] for l in ls)
    counted=0
    for row in summary['ragas_rows']:
        if row['value'] is None:continue
        calls=groups['ragas:'+row['id']];outputs=[util.content(r) for l,p,r in calls if l['endpoint']=='responses'];name=row['metric']
        if 'faithfulness' in name:
            verdicts=outputs[-1]['statements'];actual=sum(bool(v['verdict']) for v in verdicts)/len(verdicts)
        elif 'context_precision' in name:
            verdicts=[int(o['verdict']) for o in outputs];assert len(verdicts)<=3;actual=sum(v*sum(verdicts[:i+1])/(i+1) for i,v in enumerate(verdicts))/(sum(verdicts)+1e-10)
        else:
            vectors=[r['data'] for l,p,r in calls if l['endpoint']=='embeddings'];query=vectors[0][0]['embedding'];questions=[r['embedding'] for r in sorted(vectors[1],key=lambda v:v['index'])];actual=statistics.mean(util.cosine(query,v) for v in questions)*int(not all(o['noncommittal'] for o in outputs))
        assert abs(actual-row['value'])<1e-8;counted+=1
    for branch,info in summary['branches'].items():
        assert info['source_control_passes']==sum(c['component_success'][branch] for c in checks)
        for name,m in info['metrics'].items():
            rows=[r for r in summary['ragas_rows'] if r['branch']==branch and r['metric']==name];values=[r['value'] for r in rows if r['value'] is not None]
            assert m['mean']==(statistics.mean(values) if values else None) and m['scored']==len(values)
    verification={'archive_verified':True,'frozen_code_and_requests_verified':True,'all_source_labels_before_answers':True,'provider_records_checked':len(ls),'workflow_checks_recomputed':len(checks),'ragas_values_recomputed':counted,'source_recipient_bindings_checked':binding_count,'email_reviews_checked':len(reviews),'new_cost_usd':cost,'combined_cost_usd':combined,'cap_usd':2,'api_calls':0}
    if persist:
        write(ROOT/'reports/calibrated_check_verification.json',verification);write(ROOT/'reports/calibrated_check_branches.json',details);document(summary,verification,details,reviews)
    return verification

def document(summary,v,details,reviews):
    lines=['# Calibrated output: four new-request end-to-end check','',
        f"Technical completion: **{summary['technical_completed']}/4**. Academia source/control behaviour: **{summary['branches']['academic']['source_control_passes']}/4**; market: **{summary['branches']['market']['source_control_passes']}/4**.",
        '', 'Four assistant-authored, source-informed fictional requests were fixed with code/settings before acquisition: forest inventory (direct), environmental microfluidic handling (complementary), strict natural/polymer versus metal coating compatibility, and out-of-scope musicology investment. Known technology families and a deliberately unsupported case; not independent researcher questions or a population sample.',
        '', 'Actual planner/query embeddings and semantic academic/hybrid market searches ran for all requests. All pool labels were acquired with Strong before any recommendation. New selections, independent verification and editable drafts used actual app jobs. The conditional market expectation for the strict coating case was resolved from pre-answer source labels by a rule frozen before acquisition; its original request remains intact. No request or first answer was replaced, and no product tuning occurred during the check.',
        '', '## Separate branch outcomes','', '| Case | Branch | Expected behaviour | Source/control pass | Public email/draft | Returned IDs |','|---|---|---|---|---|']
    for d in details:lines.append('| '+' | '.join([d['case_id'],d['branch'],d['expected'],str(d['source_control_pass']),str(d['public_email_and_draft']),', '.join(d['returned_ids']) or 'none'])+' |')
    lines+=['', '| Branch | Requested shortlists | Supported plus published email/draft |','|---|---:|---:|']
    for branch in ('academic','market'):
        rs=[r for r in details if r['branch']==branch and r['expected']=='shortlist'];lines.append(f"| {branch} | {len(rs)} | {sum(bool(r['required_ready']) for r in rs)}/{len(rs)} |")
    lines+=['', 'Source/control behaviour includes appropriate abstention and is not recommendation accuracy. Readiness here requires source support and a sourced recipient/draft; it is not the historical full strict rubric or proof that an investigator can be reached. Source labels and factual reviews are supplementary model judgements, not human truth. No new 8/10 strict score is claimed.',
        '', '## Supplementary email factual review','', '| Case | Status | Acceptable |','|---|---|']
    for case,review in zip(read(DATA/'resolved_cases.json'),reviews):
        lines.append(f"| {case['id']} | {review['status']} | {review['acceptable'] if review['status']=='reviewed' else 'NA'} |")
        for claim in review.get('critical_claims',[]):lines.append('\nRetained critical claim: '+claim['exact_body_quote']+' — '+claim['evidence_gap']+'\n')
    lines+=['', '## Actual RAGAS 0.4.4, Mini judge','', '| Branch | Metric | Mean | Scored / applicable | Errors or missing |','|---|---|---:|---:|']
    for branch,info in summary['branches'].items():
        for name,m in info['metrics'].items():
            value='NA' if m['mean'] is None else f"{m['mean']:.3f}";lines.append(f"| {branch} | {name} | {value} | {m['scored']}/{m['applicable']} | {m['errors_or_missing']} |")
    lines+=['', 'All returned recommendations are eligible, including inappropriate optional ones. No recommendation is NA for RAGAS, with missing required results retained as task failures. Recommendation and email grounding are separate; no averaging into accuracy. Context precision uses the actual first three eligible candidates, not selected-source filtering or relevance-based reordering. Full raw academic rankings and any date/participation exclusions remain in the pools. Faithfulness receives all retained branch assessment sources plus labelled user research context; email references include the bound source/contact and fixture sender.',
        '', '## Interpretation and limits','',
        'This is a new-case check of the calibrated version, not a paired old/new comparison. Previous RAGAS scores used other requests: differences cannot establish that the calibration caused an improvement. The limited sample, source-informed authorship, deliberate rejection case and same-family model judgements prevent production or independent scientific-validation claims. Missing corpus coverage, contact suitability and real collaboration/market demand remain unverified. RAGAS may penalise questions, hypotheses and scope cautions; low scores are retained rather than treated as proven factual hallucination rates.',
        '', f"Estimated new cost **${v['new_cost_usd']:.6f}**, within $0.69; combined with prior pilot/regression **${v['combined_cost_usd']:.6f}**, below the existing $2 cap. No document embeddings rebuilt, no model substitution, real email sending, email-client opening, staging or commits. Query and metric embedding calls are included. Standard token-rate estimate, not invoice.",
        '', f"Offline audit verified {v['provider_records_checked']} request/usage records, all label-before-answer timestamps, four workflow checks and {v['ragas_values_recomputed']} metric values. Reproduce without API calls: `python3 scripts/report_calibrated_check.py`. Protocol/cases/raw evidence are in `data/calibrated_check/`; job bindings support timestamp reproduction without the app database. Every individual score/error is retained in `reports/calibrated_check.json`. The earlier evaluated submission ZIP is unchanged.",'']
    lines.extend(['', '## Specific failures and reviewer uncertainty', '', 'C01 academia: the chosen forest point-cloud project was source-labelled 1. Two source-labelled-2 alternatives were already retrieved (Bretagne Sud rank3; Helsinki rank4). This is a selection/verification failure on available evidence, not proof of an embedding miss.', '', 'C01 market: Arbonaut ranked first and was source-labelled 2. Its verifier returned accept=true but input_compatible=false because explicit LiDAR/point-cloud methods were not documented, with material_gap=false and contribution_type=complementary. The code gate suppressed it. The request required documented operational forestry workflows from the company, not mandatory company LiDAR expertise. This exposes a possible mandatory-versus-optional constraint error. The frozen first outcome remains failed.', '', 'C02 academia: a source-supported Newcastle project was returned, but no retained email was available. The contact-needed result was honest; it still prevents a ready academic introduction. Re-embedding cannot supply a missing contact route.', '', 'The Mini email reviewer rejected C01/C02 while its prose acknowledged support; C01 also included an invented ellipsis inside a supposedly exact critical quotation. These require adjudication, not automatic treatment as demonstrated factual hallucinations. C03 additionally raises a substantive scope dispute: cellulose modification and water repellency for paper/nonwovens may not establish the requested packaging-film processing/barrier expertise. The pre-answer Strong source label remains 2. This disagreement is not silently resolved in favour of either model.', '', 'Next work should target branch-specific required/optional constraints, choosing the documented requested activity, and contact coverage/mapping. Do not buy embedding fine-tuning or a full RAGAS rerun on these results. For the clear C01 failures, model-labelled relevant sources were already retrieved.', ''])
    (ROOT/'docs/calibrated-check-results.md').write_text('\n'.join(lines))

if __name__=='__main__':print(json.dumps(audit(),indent=2))
