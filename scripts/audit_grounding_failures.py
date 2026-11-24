"""Post-hoc assistant review of frozen grounding failures and retrieval. No API calls.

Classifications are qualitative implementation review, not independent new grades.
"""
import gzip,hashlib,json,statistics
from pathlib import Path
try:
    from . import prepare_branch_evaluation as prep
except ImportError:
    import prepare_branch_evaluation as prep
ROOT=Path(__file__).resolve().parent.parent
# All rejected recommendation statements are reviewed, not selected examples.
REVIEW={
 ('F01','academic'):{'transfer_hypothesis':[6],'overstated_transfer':[7],'question_or_self_reference':[8,9],'scope_caution':[10,11,12,13,14,20,21]},
 ('F01','market'):{'transfer_hypothesis':[8],'overstated_transfer':[9],'question_or_self_reference':[10],'scope_caution':[13,14,15,16,24,25,26]},
 ('F03','academic'):{'transfer_hypothesis':[9,10],'question_or_self_reference':[11,12],'scope_caution':[13,15,24,26],'unsupported_collective_attribution':[14,25]},
 ('F03','market'):{'transfer_hypothesis':[6,7,11],'overstated_transfer':[8],'question_or_self_reference':[10],'scope_caution':[12,13,14,15,20,21,22]}}
DESCRIPTIONS={
 'transfer_hypothesis':'A proposed discussion or method-transfer possibility, not an externally established collaboration. Preserve uncertainty; verify factual premises.',
 'overstated_transfer':'Wording treats task-specific diagnostic/scale-up usefulness as supported more directly than the retained source establishes. This is a real calibration risk, not evidence of a missing retrieved document.',
 'question_or_self_reference':'The extraction describes what the answer asks. The external source need not contain this generated question; the rejection is not by itself a product factual hallucination.',
 'scope_caution':'A limitation or epistemic caution, such as unconfirmed access or interest. Source silence is a reason for caution; absence of identical caution wording is not by itself a fabricated capability.',
 'unsupported_collective_attribution':'Generic consortium wording exceeds this retained single-participant record. Prefer neutral project-level attribution; one participant does not establish a consortium.'}

def archive(folder):
    meta=prep.load(folder/'evidence_manifest.json');raw=(folder/'evidence.jsonl.gz').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==meta['sha256']
    entries=[json.loads(line) for line in gzip.decompress(raw).decode().splitlines()];assert len(entries)==meta['entries']
    return {e['path']:e['data'] for e in entries}
def response_json(response):
    return json.loads(''.join(c.get('text','') for m in response['output'] for c in m.get('content',[]) if c.get('type')=='output_text'))

def audit():
    records=archive(ROOT/'data/duplicate_regression');parent=archive(ROOT/'data/branch_pilot');original=prep.read_archive(ROOT)
    ledger=[v for k,v in records.items() if k.startswith('ledger/')];assert all(v['status']=='completed' for v in ledger)
    review=[];rank_rows=[];counts={key:0 for key in DESCRIPTIONS};source_facts=[]
    for (cid,branch),mapping in REVIEW.items():
        out=records['outputs/v3-'+cid+'.json'];pool=records['pools/v3-'+cid+'.json'];old=parent['workflow/previous/pools/previous-'+cid+'.json']
        assert pool['sources']==old['sources'] and pool['academic_retrieval']==old['academic_retrieval'] and pool['prepared']['candidates']==old['prepared']['candidates']
        match=next(m for m in out['run']['matches'] if m['kind']==branch);source=next(s for s in pool['sources'] if s['id']==match['id']);quote=match['evidence_quote'];assert quote in source['description']
        ids=prep.ranked_ids(pool,branch);rank=ids.index(match['id'])+1
        faith_context=[prep.source_text(s) for s in pool['sources'] if s['kind']==branch]
        assert any(quote in text for text in faith_context)
        rank_rows.append({'case_id':cid,'branch':branch,'id':match['id'],'name':match['name'],'title':match['title'],'rank':rank,'retrieval_pool_size':len(ids),
            'selected_in_context_precision_prefix':match['id'] in ids[:3],'selected_quote_present_in_faithfulness_context':True,
            'description_and_quoted_source_retrieved':True,'pre_answer_model_relevance_label':records['labels/v3-'+cid+'.json']['labels'][match['id']],
            'source_url':source['source_url'],'source_description':source['description'],'user_request':pool['case']['abstract'],'quoted_evidence':quote,
            'generated_bridge':match['contribution_bridge'],'retrieval_identical_to_previous_version':True})
        run_id='ragas:'+cid+'-'+branch+'-v3-recommendation_faithfulness';calls=[l for l in ledger if l['run_id']==run_id and l['endpoint']=='responses'];last=max(calls,key=lambda l:l['sequence'])
        verdicts=response_json(records['responses/'+f"{last['sequence']:05}.json"])['statements'];rejected={i for i,v in enumerate(verdicts) if not v['verdict']}
        classified={i:category for category,indices in mapping.items() for i in indices}
        assert set(classified)==rejected and sum(len(indices) for indices in mapping.values())==len(rejected)
        for i in sorted(rejected):
            category=classified[i];counts[category]+=1
            review.append({'case_id':cid,'branch':branch,'statement_index':i,'category':category,'statement':verdicts[i]['statement'],'judge_reason':verdicts[i]['reason'],'review_interpretation':DESCRIPTIONS[category]})
        source_facts.append({'case_id':cid,'branch':branch,'source_id':source['id'],'source_quote':quote,'source_url':source['source_url'],'recorded_participant_count':len(source.get('participants') or []) if branch=='academic' else None})
    # Reproduce the pre-existing retrieval-only comparison on all eight shortlist cases.
    cases=prep.load(ROOT/'data/contribution_release/cases.json')['cases'];retrieval={}
    for branch in ('academic','market'):
        retrieval[branch]={}
        for arm,suffix in [('semantic_or_hybrid',''),('keyword','B')]:
            values=[]
            for case in cases:
                if case[branch+'_expected']!='shortlist':continue
                cid=case['id'];union={}
                for tail in ('','B'):
                    for mid,label in original['labels/'+cid+tail+'.json']['labels'].items():
                        if mid in union:assert union[mid]==label
                        union[mid]=label
                labels={mid:l for mid,l in union.items() if mid.startswith('academic:')==(branch=='academic')}
                score=prep.retrieval_scores(prep.ranked_ids(original['pools/'+cid+suffix+'.json'],branch),labels)
                assert score['precision_at_3'] is not None and score['hit_at_3'] is not None;values.append(score)
            retrieval[branch][arm]={'cases':len(values),'mean_precision_at_3':statistics.mean(v['precision_at_3'] for v in values),'hit_at_3_count':sum(v['hit_at_3'] for v in values),
                'scope':'Historical consumed synthetic requests; pooled pre-answer model labels, not exhaustive corpus recall or human truth.'}
    result={'scope':'Post-hoc implementation-assistant qualitative review of all rejected recommendation statements on the two V3 RAGAS cases. Not independent expert grades; no corrected faithfulness score.',
        'reviewed_rejections':len(review),'classification_counts':counts,'classifications':review,'retrieval_rows':rank_rows,'historical_retrieval_comparison':retrieval,'source_facts':source_facts,
        'conclusion':'Relevant evidence was retrieved and present in faithfulness contexts. Fixed retrieval cannot explain score changes between these versions by an embedding change. Ranking/coverage can still improve; missed relevant corpus records are not ruled out.',
        'api_calls':0,'api_cost_usd':0,'embeddings_rebuilt':False,'grades_replaced':False,
        'input_hashes':{name:prep.sha(ROOT/name) for name in ['data/duplicate_regression/evidence.jsonl.gz','data/branch_pilot/evidence.jsonl.gz','data/contribution_release/evidence.jsonl.gz','scripts/audit_grounding_failures.py']}}
    prep.save(ROOT/'reports/grounding_failure_audit.json',result);document(result);return result

def document(result):
    lines=['# Offline grounding diagnosis and embedding assessment','',
        '**Recommendation: do not rebuild or fine-tune embeddings yet.** On these low-scoring cases, relevant source evidence was retrieved and was present in the actual faithfulness contexts. The previous and repaired versions used identical retrieval packets. This rules out an embedding change as the cause of their score difference, not every possible underlying retrieval weakness.',
        '', 'This is a post-hoc review by the implementation assistant, not independent human/expert adjudication or another model grade. All original statements, verdicts and low scores remain unchanged. No corrected RAGAS score is calculated.',
        '', '## Where the selected evidence was found','', '| Case | Branch | Selected organisation | Rank / candidates | In top-three context-precision prefix? | In actual faithfulness context? |','|---|---|---|---|---|']
    for row in result['retrieval_rows']:lines.append(f"| {row['case_id']} | {row['branch']} | {row['name']} | {row['rank']}/{row['retrieval_pool_size']} | {row['selected_in_context_precision_prefix']} | True |")
    lines+=['', 'F03 academic EPFL ranked sixth; F01 market Allengra ranked fourth. The fixed top-three context-precision metric omits their selected source, while faithfulness sees the full retained branch assessment evidence. A low top-three context score therefore cannot be read as proof that the selected source was absent from the agent or faithfulness judge.',
        '', '## Specific content findings','',
        '1. **Heat-pump academic bridge:** the source explicitly describes compensation-method refinement and Round Robin Tests. The generated explanation adds that it can inform temperature/flow-versus-model discrepancy analysis. That is a proposed transfer, not an explicitly documented diagnostic service or uncertainty protocol. Present it as a question with an acknowledged evidence gap.',
        '2. **Heat-pump company bridge:** Allengra explicitly documents flow, temperature, pressure and energy metering in heat pumps. Calling that concretely compatible with diagnosing this researcher’s model discrepancy overstates what the description establishes. Measurement coverage is documented; diagnostic suitability remains an exploratory question.',
        '3. **Polymer academic bridge:** EPFL documents protein/oil multilayers, dynamic covalent crosslinking and intra/inter-layer property control. These give a plausible complementary-method discussion; transfer to the user’s unspecified polymer preparation/wettability experiment remains unverified. The record lists one participant, so universal consortium wording is not supported by that record. Prefer project-level attribution.',
        '4. **Coating company bridge:** PVT explicitly documents vacuum coating processes, protective coatings and coating systems. Its retained description does not establish polymer-substrate compatibility, the researcher’s preparation route or scale-up advice. Ask about those first; do not present them as documented capabilities.',
        '', 'These include real wording/knowledge gaps as well as evaluator limitations. An embedding model cannot supply a capability absent from the source description. A better ranking could offer alternatives, but that is a separate hypothesis to test.',
        '', '## All rejected recommendation statements reviewed','', '| Interpretation category | Extracted statements |','|---|---:|']
    for category,count in result['classification_counts'].items():lines.append(f'| {category} | {count} |')
    lines+=['', f"All {result['reviewed_rejections']} rejected statements across the four recommendation outputs are included. Counts refer to extracted statements, not distinct product errors: repeated consortium cautions describe the same underlying template defect. These qualitative categories do not create a new error rate, justify deleting inconvenient claims or prove all judge rejections are wrong.",
        '', 'The large caution/self-reference groups include statements that activity/access/interest need confirmation and statements describing an exploratory question. The judge often rejects these because the external source does not contain that caution/question verbatim. Source silence about availability should not be converted into a positive access claim merely to improve a metric. Preserve uncertainty and the original low scores.',
        '', '## Existing retrieval comparison, reproduced without embeddings/API calls','', '| Branch | Method | Labelled shortlist cases | Precision@3 | Hit@3 |','|---|---|---:|---:|']
    for branch,arms in result['historical_retrieval_comparison'].items():
        for arm,m in arms.items():lines.append(f"| {branch} | {arm} | {m['cases']} | {m['mean_precision_at_3']:.3f} | {m['hit_at_3_count']}/{m['cases']} |")
    lines+=['', 'The academic semantic method and market hybrid method had higher mean top-three model-labelled precision than the keyword baseline on these eight consumed requests. This is a limited historical diagnostic, not proof of encoder superiority, unseen-query generalisation or exhaustive recall. BM25 academic hit@3 also reached all eight, so dense embeddings are not established as necessary here.',
        '', '## Applied correction and next check','',
        'Applied a small offline-tested interface/output correction: literal documented evidence and the researcher’s need are separated from the exploratory transfer question; model compatibility reasoning remains in the trace for inspection. Academic cards and emails use neutral project-level attribution and do not assert an unestablished consortium or imply all quoted work is future work. Source checks, input compatibility verification and limitations remain. This changes actual user-facing output, not benchmark inputs alone. The new candidate is ungraded: 357 Python tests and 27 frontend checks pass, but no paid quality/RAGAS gain is claimed. Code and unchanged embedding/data references are pinned in `data/branch_evaluation/grounding_calibration_manifest.json`; original V3 scores and failed pilot remain preserved.',
        '', 'Do not train embeddings or buy the full RAGAS rerun now. If ranking later proves limiting, use fixed fresh queries with independently assessed relevant projects and hard negatives, then compare cached BM25, semantic and hybrid retrieval on the same corpus before selecting an encoder or chunking change. Source-level material/method evidence must exist; re-embedding cannot establish missing facts.',
        '', 'Full extracted statements, verdict reasons, source quotations, positions and classifications: `reports/grounding_failure_audit.json`. Reproduce: `python3 scripts/audit_grounding_failures.py`. No new API calls, embeddings or grades.','']
    (ROOT/'docs/grounding-failure-audit.md').write_text('\n'.join(lines))

if __name__=='__main__':
    result=audit();print(json.dumps({k:result[k] for k in ('reviewed_rejections','classification_counts','historical_retrieval_comparison','api_calls','grades_replaced')},indent=2))
