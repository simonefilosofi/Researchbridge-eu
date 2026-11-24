"""Prepare branch-specific RAGAS inputs and audit saved source metrics. No API calls.

Historical observations are diagnostic only; this does not evaluate the new candidate.
"""
import argparse,ast,gzip,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def load(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def read_archive(root):
    folder=root/'data/contribution_release';meta=load(folder/'evidence_manifest.json');blob=(folder/'evidence.jsonl.gz').read_bytes()
    if hashlib.sha256(blob).hexdigest()!=meta['sha256']:raise ValueError('Historical archive checksum mismatch')
    entries=[json.loads(x) for x in gzip.decompress(blob).decode().splitlines()]
    if len(entries)!=meta['entries']:raise ValueError('Historical archive entry count mismatch')
    return {e['path']:e['data'] for e in entries}

def source_text(source):
    """Retain source facts/provenance, without answer-conditioned rewriting."""
    lines=[str(source.get('name','')),str(source.get('title','')),str(source['description']),
           'Country: '+str(source.get('country','')),'Source: '+str(source.get('source_url',''))]
    for key,label in [('institution_role','Listed institution role'),('project_dates','Scheduled project dates'),('identity_note','Identity limitation')]:
        if source.get(key):lines.append(label+': '+str(source[key]))
    if source.get('participants'):lines.append('Listed project participants: '+json.dumps(source['participants'],ensure_ascii=False))
    for c in source.get('contacts',[]):
        lines.append('Published contact record: '+json.dumps(c,ensure_ascii=False))
    return '\n'.join(lines)

def recommendation_text(run,branch):
    """Exact visible wording, not a model-generated summary or factual repair."""
    matches=[m for m in run.get('matches',[]) if m['kind']==branch];parts=[]
    for m in matches:
        sections=m.get('recommendation_sections')
        parts.extend([m['name'],m['title'],m.get('location',m.get('country','')),m.get('evidence_label',''),m.get('identity_note','')])
        if sections:
            for label,key in [('Documented evidence','documented_evidence'),('Potential contribution — to investigate','potential_contribution'),('What needs confirmation','verification_needed')]:
                parts.append(label+': '+sections[key])
        else:parts.append(m.get('reason',''))
        # The source-reader background panel is evidence, not generated answer text.
        # Keep its complete description in contexts; retain every generated claim/quote here.
        parts.append('Source: '+m.get('source_url',''))
        if m.get('project_dates'):parts.append('Scheduled project dates: '+m['project_dates'])
        # Preserve contact purpose/scope and all visible cautionary text, including weak claims.
        for c in m.get('contacts',[]):
            parts.extend([c.get('value',''),c.get('purpose',''),c.get('scope',''),'Published contact source: '+c.get('source_url','')])
        parts.extend(m.get('gaps',[]))
    if not matches:
        # Overall notice may discuss both branches; never substitute market wording for academic behaviour.
        parts.append(run.get('question') or branch.capitalize()+' result: '+str(run.get('component_status',{}).get(branch,'not_run')))
    return '\n\n'.join(str(p) for p in parts if p)

def ranked_ids(pool,branch):
    if branch=='academic':
        return ['academic:'+str(p['project_id']) for p in (pool.get('academic_retrieval') or {}).get('passages',[])]
    return [c['entity']['market_id'] for c in pool['prepared']['candidates']]

def retrieval_scores(ids,labels):
    """Fixed-k precision and pooled recall; missing labels never count as negatives."""
    ids=list(dict.fromkeys(ids));missing=[i for i in ids if i not in labels]
    positives={i for i,label in labels.items() if label['relevance']==2}
    top=ids[:3];top_missing=[i for i in top if i not in labels]
    return {'retrieved':len(ids),'unlabelled_ids':missing,
        'precision_at_3':None if top_missing else sum(i in positives for i in top)/3,
        'hit_at_3':None if top_missing else int(any(i in positives for i in top)),
        'recall_within_labelled_union_at_3':None if top_missing or not positives else sum(i in positives for i in top)/len(positives),
        'labelled_union_relevant':len(positives)}

def build_sample(case,output,pool,labels,branch,arm,sender_context=None):
    if output['source_sha256']!=pool['source_sha256']:raise ValueError('Output/pool binding mismatch')
    digest=hashlib.sha256(json.dumps(pool['sources'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    if digest!=pool['source_sha256']:raise ValueError('Source contents changed')
    sources=[s for s in pool['sources'] if s['kind']==branch];byid={s['id']:s for s in sources}
    ids=list(dict.fromkeys(ranked_ids(pool,branch)))
    missing=[i for i in ids if i not in byid]
    if missing:raise ValueError('Retrieved source missing from canonical evidence: '+repr(missing))
    run=output.get('run') or {};matches=[m for m in run.get('matches',[]) if m['kind']==branch]
    for m in matches:
        if m['id'] not in byid or m.get('evidence_quote','') not in byid[m['id']]['description']:raise ValueError('Recommendation evidence mismatch')
    expected=case[branch+'_expected'];need=run.get('intent',{}).get('academic_need' if branch=='academic' else 'capability_need','')
    # Project the task onto one branch using its archived planned need. Keep the full
    # request separately and as labelled grounding context; never demand both branches from one answer.
    user_input=('Identify source-supported potential '+('academic collaborators' if branch=='academic' else 'market partners')+' for this research need: '+need) if need else case['abstract']
    if branch=='market':
        intent=run.get('intent',{})
        user_input+='\nPurpose: '+case['purpose']+'; allowed countries: '+json.dumps(intent.get('countries',[]))+'; excluded countries: '+json.dumps(intent.get('excluded_countries',[]))
    response=recommendation_text(run,branch)
    contexts=[source_text(s) for s in sources]
    retrieved=[source_text(byid[i]) for i in ids]
    self_report='USER-PROVIDED RESEARCH CONTEXT (self-report, not independently verified): '+case['abstract']
    branch_labels={i:v for i,v in labels.items() if i.startswith('academic:')==(branch=='academic')}
    drafts=[d for d in output.get('drafts',[]) if d['kind']==branch]
    email_samples=[]
    for d in drafts:
        result=d['result'];match=next((m for m in matches if m['id']==d['match_id']),None)
        if not match:raise ValueError('Draft is not bound to a returned match')
        if result.get('status')!='drafted':continue
        recipient=result.get('recipient');source=byid[match['id']]
        if recipient!=source.get('email'):raise ValueError('Draft recipient source mismatch')
        email_samples.append({'match_id':match['id'],'user_input':user_input+'\n\nDraft an exploratory introduction to '+match['name']+'.',
            'response':'To: '+recipient+'\nSubject: '+result['subject']+'\n\n'+result['body'],
            'retrieved_contexts':[source_text(source),self_report]+(['USER-PROVIDED SENDER DETAILS (fictional evaluation input, not independently verified): '+json.dumps(sender_context,ensure_ascii=False)] if sender_context else []),
            'faithfulness_applicable':bool(sender_context),
            'notice':'Sender identity is user supplied; requests/hypotheses are not confirmed recipient capabilities. No email sent.'})
    returned=[m['id'] for m in matches]
    labelled_returned=[i for i in returned if i in branch_labels]
    fit=sum(branch_labels[i]['relevance']==2 for i in labelled_returned)
    return {'case_id':case['id'],'arm':arm,'branch':branch,'expected_behaviour':expected,'source_sha256':pool['source_sha256'],
        'historical_only':True,'original_request':case['abstract'],'user_input':user_input,'response':response,
        'retrieval_ids':ids,'retrieved_contexts':retrieved,'assessment_source_ids':[s['id'] for s in sources],
        'faithfulness_contexts':contexts+[self_report],
        'ragas_applicability':{'faithfulness':bool(matches),'answer_relevancy':bool(matches),
            'llm_context_precision_without_reference':bool(matches) and bool(retrieved)},
        'applicability_notice':'Clarification, abstention and optional-branch compliance use task checks; generic QA relevance is not a substitute. Report every NA, failure and missing score.',
        'drafts':email_samples,'returned_ids':returned,
        'retrieval_metrics':retrieval_scores(ids,branch_labels),
        'selection_metrics':{'returned':len(returned),'unlabelled':len(returned)-len(labelled_returned),
            'returned_precision':fit/len(returned) if returned and len(labelled_returned)==len(returned) else None,
            'source_supported_shortlist':bool(returned) and fit>=1 and fit/len(returned)>=2/3},
        'public_email_and_draft':bool(matches) and all(any(d['match_id']==m['id'] for d in email_samples) for m in matches)}

def summary(samples,report_rows):
    result={}
    for arm in ('current','keyword_baseline'):
        result[arm]={}
        for branch in ('academic','market'):
            rows=[s for s in samples if s['arm']==arm and s['branch']==branch]
            required=[s for s in rows if s['expected_behaviour']=='shortlist']
            metrics={}
            for key in ('precision_at_3','hit_at_3','recall_within_labelled_union_at_3'):
                values=[s['retrieval_metrics'][key] for s in required if s['retrieval_metrics'][key] is not None]
                metrics[key]={'mean':statistics.mean(values) if values else None,'scored':len(values),'applicable':len(required)}
            result[arm][branch]={'cases':len(rows),'requested_shortlists':len(required),
                'source_supported_shortlists':sum(s['selection_metrics']['source_supported_shortlist'] for s in required),
                'public_email_and_draft':sum(s['public_email_and_draft'] for s in required),
                'source_supported_with_public_email_and_draft':sum(s['selection_metrics']['source_supported_shortlist'] and s['public_email_and_draft'] for s in required),
                'existing_expected_behaviour_passes':sum(report_rows[(arm,s['case_id'])]['component_success'][branch] for s in rows),
                'retrieval_metrics':metrics}
    return result

def sender_fixture(records):
    """Obtain sender identity from archived request-building code, never from an answer."""
    text=records['source_snapshot/scripts__evaluate_complete_workflow.py.json']['text'];found=set()
    for node in ast.walk(ast.parse(text)):
        if not isinstance(node,ast.Dict):continue
        values={key.value:value.value for key,value in zip(node.keys,node.values) if isinstance(key,ast.Constant) and isinstance(value,ast.Constant)}
        if isinstance(values.get('sender'),str) and isinstance(values.get('institution'),str):found.add((values['sender'],values['institution']))
    if len(found)!=1:raise ValueError('Sender fixture is ambiguous; do not derive reference facts from generated drafts')
    sender,institution=found.pop();return {'sender':sender,'institution':institution}

def metric_inputs(samples):
    """RAGAS SingleTurnSample-compatible payloads, separated by branch and output unit."""
    rows=[]
    for sample in samples:
        identity={k:sample[k] for k in ('case_id','arm','branch')}
        for metric,applicable in sample['ragas_applicability'].items():
            contexts=sample['faithfulness_contexts'] if metric=='faithfulness' else sample['retrieved_contexts']
            rows.append(dict(identity,unit='recommendation',metric=metric,applicable=applicable,
                sample={'user_input':sample['user_input'],'response':sample['response'],'retrieved_contexts':contexts}))
        for draft in sample['drafts']:
            rows.append(dict(identity,unit='email',match_id=draft['match_id'],metric='faithfulness',applicable=draft['faithfulness_applicable'],
                sample={k:draft[k] for k in ('user_input','response','retrieved_contexts')}))
    return rows

def document(root,result):
    lines=['# Separate academia and market evaluation — offline preparation','',
        'No paid calls or RAGAS scoring were performed. The following numbers are reconstructed from the previous frozen contribution-release answers and pre-answer model source labels. They do not evaluate the new compatibility candidate and do not replace the historical 8/10 strict result.',
        '', '## Historical branch diagnostics','',
        '| Measure | Academia | Market |','|---|---:|---:|']
    a=result['results']['current']['academic'];m=result['results']['current']['market']
    for label,key in [('Requested shortlists','requested_shortlists'),('Source-supported shortlists','source_supported_shortlists'),('Public email and generated draft','public_email_and_draft'),('Source-supported plus email and draft','source_supported_with_public_email_and_draft')]:
        lines.append(f'| {label} | {a[key]}/8 | {m[key]}/8 |')
    lines+=['| Appropriate source/control behaviour, including non-shortlist cases | '+str(a['existing_expected_behaviour_passes'])+'/10 | '+str(m['existing_expected_behaviour_passes'])+'/10 |']
    for label,key in [('Mean retrieval precision@3','precision_at_3'),('Retrieval hit@3','hit_at_3'),('Mean recall@3 within labelled current/baseline union','recall_within_labelled_union_at_3')]:
        lines.append(f"| {label} | {a['retrieval_metrics'][key]['mean']:.3f} | {m['retrieval_metrics'][key]['mean']:.3f} |")
    lines+=['', 'Eight cases request a shortlist in each branch. One asks for clarification; another requires unsupported market-mandate abstention and makes academia optional. Thus 8/8 emails/drafts does not imply 8/8 suitable matches. Source-supported plus email/draft is a branch diagnostic, not the full custom-judge strict acceptance rule.',
        '', 'Academic retrieval has a relevant result among the first three on all eight requests. Market retrieval does so on six. Selection considers more than three candidates, so its supported-selection count can exceed top-three retrieval hits. Precision@3 counts relevance-2 labels with denominator fixed at three; relevance-1 topical matches are not positives. Recall is limited to the labelled current/baseline union, not the full corpus. Labels are model judgements, not human truth.',
        '', '## Paired keyword baseline','', '| Branch | Source-supported shortlists | Source-supported plus email/draft | Mean retrieval precision@3 |','|---|---:|---:|---:|']
    for branch in ('academic','market'):
        r=result['results']['keyword_baseline'][branch]
        lines.append(f"| {branch.capitalize()} | {r['source_supported_shortlists']}/8 | {r['source_supported_with_public_email_and_draft']}/8 | {r['retrieval_metrics']['precision_at_3']['mean']:.3f} |")
    lines+=['', '## New candidate: implemented, not yet quality-evaluated','',
        '- The verifier reports whether the activity is documented, whether inputs/materials/workflows are compatible, whether a material method gap remains, and whether the contribution is direct, complementary or topic-only. Code rejects unsupported/incompatible/topic-only proposals even when accept=true. A source-indexed compatibility quote and explanation are retained.',
        '- Optional branches require strength-3 selection and independently reviewed direct contribution. Unrequested branches return no lead. Classification uses the actual user request, never benchmark expected-behaviour labels. Required branches still allow useful complementary methods. Missing confirmed willingness/access alone does not invalidate a method.',
        '- Detail popups separate literal documented evidence, a potential contribution to investigate, and what needs confirmation. Email drafting remains separate and subject to human review. No new provider calls, contact harvesting, embedding rebuild or model training.',
        '', 'These are hypothesis-driven changes. More abstention can improve precision while reducing coverage. Model compatibility judgements can still be wrong; deterministic gates verify their contract, not scientific truth. The prior 8/10 score belongs to the previous archived version. No consumed final request is silently replaced or treated as a fresh test.',
        '', '## RAGAS preparation','',
        f"Prepared {result['samples']} branch/arm observations and {result['email_samples']} bound email samples. `data/branch_evaluation/ragas_inputs.json` contains RAGAS SingleTurnSample-compatible user_input, response and retrieved_contexts payloads, plus applicability and branch/output-unit metadata. The file contains inputs, not scores.",
        '', 'Recommendation rendering retains exact visible text, contacts and caveats; it omits internal status/ID/usage serialization. The copied source-reader background description is retained in full as context, rather than duplicated into the answer and diluting its generated claims. New structured sections follow their visible wording. No paraphrasing or factual repair. Original requests are retained; relevance uses a clearly labelled branch-task projection from the archived planner need, so the academia answer is not penalised for omitting the market answer.',
        '', 'Faithfulness uses the retained branch assessment sources plus labelled user research self-report. Email faithfulness uses its bound source/contact, user research and fictional sender details from archived request-building code, never reference facts extracted from the generated draft. Context precision uses the actual branch retrieval order and does not filter to the chosen match. The metric remains answer-conditioned usefulness, not exhaustive recall. Email context precision is not reported as a separate trivial one-source score.',
        '', 'Clarification, optional-branch compliance and appropriate abstention stay in task checks; generic answer relevance is NA when no recommendation is made. Every returned recommendation is scored, including optional or inappropriate ones, so weak optional leads are not hidden. Keep every NA/error and report scored/applicable denominators. Recommendation and email faithfulness must remain separate, alongside academia/market splits; never average these into a new accuracy score.',
        '', 'Before paid evaluation, freeze judge model, encoder, output allowances, RAGAS version, samples and spending cap. Re-evaluate old and candidate answers under this same adapter and identical settings on predeclared requests. Consumed cases can support a paired development diagnostic; a fresh quality claim needs fresh requests. Previously mixed raw-JSON RAGAS values are not directly comparable. Existing RAGAS prompts/algorithms should remain unchanged.',
        '', '## Reproduce without API spending','', '```sh','python3 scripts/prepare_branch_evaluation.py','python3 -m unittest tests.test_branch_evaluation tests.test_contribution_matching','```','',
        'Structured metrics and scored/applicable counts: `reports/branch_evaluation_preparation.json`. New candidate hashes: `data/branch_evaluation/candidate_manifest.json`. The existing professor submission folder/ZIP retains the evaluated previous release; it was not overwritten with this ungraded candidate. No files were committed or staged.','']
    (root/'docs/branch-evaluation.md').write_text('\n'.join(lines))

def prepare(root=ROOT,destination=None):
    destination=destination or root/'data/branch_evaluation';records=read_archive(root)
    cases=load(root/'data/contribution_release/cases.json')['cases'];report=load(root/'reports/contribution_final.json')
    report_rows={(arm,r['case_id'].removesuffix('B') if arm=='keyword_baseline' else r['case_id']):r for arm,key in [('current','rows'),('keyword_baseline','baseline_rows')] for r in report[key]}
    samples=[];sender=sender_fixture(records)
    for case in cases:
        labels={}
        for suffix in ('','B'):
            labelled=records['labels/'+case['id']+suffix+'.json']
            labelled_pool=records['pools/'+case['id']+suffix+'.json']
            if labelled['source_sha256']!=labelled_pool['source_sha256']:raise ValueError('Label/pool binding mismatch')
            for mid,label in labelled['labels'].items():
                if mid in labels and labels[mid]!=label:raise ValueError('Conflicting union labels')
                labels[mid]=label
        for arm,suffix in [('current',''),('keyword_baseline','B')]:
            cid=case['id']+suffix;output=records['outputs/'+cid+'.json'];pool=records['pools/'+cid+'.json']
            for branch in ('academic','market'):samples.append(build_sample(case,output,pool,labels,branch,arm,sender_context=sender))
    protocol={'version':'branch-separated-offline-v1','scope':'Diagnostic preparation from historical fixed outputs. No new candidate answers, RAGAS grades or API calls.',
        'models':'Future paid evaluation must freeze judge model, output limits, encoder and RAGAS version identically across arms before execution.',
        'metrics':['faithfulness','answer_relevancy','llm_context_precision_without_reference'],
        'units':'Academia and market separately; recommendation and email samples separately. Never average into a new accuracy score.',
        'user_input':'Branch-scoped task from the archived planner need plus hard market constraints. Full original request retained separately. This is a diagnostic task projection, not a verbatim original-question metric.',
        'rendering':'Deterministic exact visible text. No paraphrasing, factual repair, removal of caveats or unsupported visible claims. Full original descriptions retained.',
        'context_precision':'Actual branch-specific retrieval order, never reordered using labels or filtered to the chosen match. Answer-conditioned usefulness, not exhaustive recall.',
        'sender_provenance':'Fictional sender/institution from retained request-building code, never extracted from generated answer text.',
        'faithfulness':'All retained branch assessor sources plus labelled user self-report. Email grounding uses its bound source/contact record plus labelled self-report. Not a hallucination-rate guarantee.',
        'source_metrics':'Existing pre-answer model labels, relevance==2 positive. Precision@3 denominator is fixed at 3. Recall is only within the labelled current/baseline union, not corpus-wide. No human truth claim.',
        'comparability':'This preparation changes representation and splits from prior mixed RAGAS. Compare old/new answers under this same adapter; do not call changes against old raw-JSON scores product improvement.',
        'policy':'Preserve every case/NA/error. No paid execution in this command. Synthetic convenience sample, already consumed.',
        'input_hashes':{name:sha(root/name) for name in ['data/contribution_release/evidence.jsonl.gz','data/contribution_release/cases.json','reports/contribution_final.json','scripts/prepare_branch_evaluation.py']}}
    save(destination/'samples.json',samples);save(destination/'ragas_inputs.json',metric_inputs(samples));save(destination/'protocol.json',protocol)
    result={'scope':protocol['scope'],'api_calls':0,'ragas_executed':False,'samples':len(samples),
        'email_samples':sum(len(s['drafts']) for s in samples),'results':summary(samples,report_rows)}
    save(root/'reports/branch_evaluation_preparation.json',result)
    document(root,result)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.parse_args()
    print(json.dumps(prepare(),indent=2))
