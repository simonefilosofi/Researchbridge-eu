"""Audit saved workflow evidence and reconstruct scores without provider calls."""
import ast,copy,gzip,hashlib,json,sqlite3,statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'data/contribution_release';RUN=ROOT/'runtime/contribution_release'
def read(p):return json.loads(Path(p).read_text())
def write(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def audit(persist=True):
    manifest=read(DATA/'evidence_manifest.json');raw=(DATA/'evidence.jsonl.gz').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==manifest['sha256']
    entries=[json.loads(line) for line in gzip.decompress(raw).decode().splitlines()]
    assert len(entries)==manifest['entries'];records={e['path']:e['data'] for e in entries}
    protocol=read(DATA/'protocol.json');cases=read(DATA/'cases.json')
    snapshot=records['source_snapshot/scripts__evaluate_complete_workflow.py.json']['text']
    assert hashlib.sha256(snapshot.encode()).hexdigest()==protocol['hashes']['scripts/evaluate_complete_workflow.py']
    namespace={'RUN':Path('/frozen-evaluation'),'read':lambda path:records[str(path.relative_to(Path('/frozen-evaluation')))]}
    nodes=[n for n in ast.parse(snapshot).body if isinstance(n,ast.FunctionDef) and n.name in ('mechanical','public')]
    assert len(nodes)==2
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<archived mechanical checks>','exec'),namespace)
    calculated={};facts_checked=0
    all_cases=cases['development']+cases['cases']+cases.get('repeats',[])
    for case in all_cases:
        for suffix in (('','B') if case.get('primary') else ('',)):
            cid=case['id']+suffix;key='outputs/'+cid+'.json'
            if key not in records:continue
            if 'grades/strong/'+cid+'.json' not in records:continue
            output=copy.deepcopy(records[key]);cs=dict(case,id=cid);pool=records['pools/'+cid+'.json']
            assert digest(pool['sources'])==pool['source_sha256']==output['source_sha256']
            auto=namespace['mechanical'](cs,output);allowed={s['id']:s for s in pool['sources']}
            for match in (output.get('run') or {}).get('matches',[]):
                source=allowed[match['id']]
                assert match['evidence_quote'] and match['evidence_quote'] in source['description']
                assert match.get('email')==source.get('email') and match['country']==source['country']
                if match.get('email'):
                    assert any(c['kind']=='email' and c['value']==match['email'] and c.get('source_url') for c in source['contacts'])
                facts_checked+=1
            grade=records['grades/strong/'+cid+'.json']
            visible=namespace['public'](copy.deepcopy(output))
            for draft in visible['drafts']:
                draft['result']={k:v for k,v in draft['result'].items() if k not in ('generator','model','usage')}
            matches=(output.get('run') or {}).get('matches',[]);drafts={d['kind']:d['result'] for d in output['drafts']}
            plain=json.dumps(visible,ensure_ascii=False)+'\n'+'\n'.join(x.get('body','') for x in drafts.values())+'\n'+'\n'.join(m.get('reason','') for m in matches)
            invalid=any(not claim['exact_answer_quote'] or claim['exact_answer_quote'] not in plain for claim in grade['critical_claims'])
            values=[s['score'] for s in grade['scores'].values() if s['score'] is not None]
            acceptable=not invalid and min(values)>0 and statistics.mean(values)>=1.5 and not grade['critical_claims']
            assert bool(acceptable)==grade['acceptable'] and invalid==grade['needs_adjudication']
            strict=auto['source_success'] and bool(acceptable)
            required=[k for k in ('academic','market') if case[k+'_expected']=='shortlist']
            ready=bool(required) and strict and all(drafts.get(k,{}).get('status')=='drafted' and bool(drafts[k].get('recipient')) for k in required)
            calculated[cid]={'strict_success':strict,'outreach_ready':ready,**auto}
    for split in ('development','final','stability'):
        path=ROOT/'reports'/('contribution_'+split+'.json')
        if not path.exists():continue
        report=read(path)
        for row in report['rows']+report.get('baseline_rows',[]):
            computed=calculated[row['case_id']]
            for key in ('strict_success','outreach_ready','source_success','checks','component_success'):
                assert computed[key]==row[key],(split,row['case_id'],key)
        for name,rows in [('current',report['rows']),('keyword_baseline',report.get('baseline_rows',[]))]:
            if not rows:continue
            assert sum(calculated[r['case_id']]['strict_success'] for r in rows)==report[name]['strict_success']
            assert sum(calculated[r['case_id']]['outreach_ready'] for r in rows)==report[name]['outreach_ready']
    ledger=sorted((v for k,v in records.items() if k.startswith('ledger/')),key=lambda r:r['sequence'])
    assert all(r['status']=='completed' for r in ledger),'Uncertain usage must be resolved before claiming complete accounting'
    for record in ledger:
        index=f"{record['sequence']:05}.json";request=records['requests/'+index];response=records['responses/'+index]
        assert hashlib.sha256(json.dumps(request['payload'],sort_keys=True).encode()).hexdigest()==record['request_sha256']
        assert response['usage']==record['usage']
    source_times=[records['labels/'+c['id']+'.json']['created_at'] for c in cases['cases']]
    bindings={}
    if (RUN/'app.db').exists():
        with sqlite3.connect((RUN/'app.db').resolve().as_uri()+'?mode=ro',uri=True) as db:
            for rid,kind,encoded,created_at in db.execute('SELECT id,kind,input_json,created_at FROM runs'):
                request_id=json.loads(encoded).get('request_id','');parts=request_id.split('-')
                if len(parts)>2 and parts[0]=='complete' and parts[1].startswith('F'):
                    bindings[rid]={'case_id':parts[1],'kind':kind,'created_at':created_at}
        write(DATA/'job_bindings.json',bindings)
    elif (DATA/'job_bindings.json').exists():bindings=read(DATA/'job_bindings.json')
    assert bindings,'Retain job bindings for offline timestamp audit'
    first=min(r['started_at'] for r in ledger if r['run_id'] in bindings)
    assert max(source_times)<first
    cost=sum(r['estimated_cost_usd'] for r in ledger);assert cost<=5
    old=read(ROOT/'reports/outreach_readiness_summary.json') if (ROOT/'reports/outreach_readiness_summary.json').exists() else None
    if old:assert old['current']['strict_success']==7 and old['current']['outreach_ready']==4
    result={'archive_checksum_verified':True,'mechanical_code_from_frozen_snapshot':True,
        'source_and_recipient_bindings_checked':facts_checked,'case_scores_recomputed':len(calculated),
        'source_labels_precede_all_final_model_answers':True,'provider_records_verified':len(ledger),
        'known_cost_usd':cost,'ceiling_usd':5.,'uncertain_attempts':0,'api_calls_during_audit':0,
        'old_workflow_benchmark_preserved':old is not None}
    if persist:write(ROOT/'reports/contribution_verification.json',result)
    return result

def document(verification):
    final=read(ROOT/'reports/contribution_final.json');dev=read(ROOT/'reports/contribution_development.json');current=final['current'];baseline=final['keyword_baseline']
    lines=['# Contribution-grounded workflow repair and evaluation','',
        f"Fresh fixed-request result: **{current['strict_success']}/10 strict tasks; {current['outreach_ready']}/{current['outreach_denominator']} fully outreach-ready requests.** Declared gate met: **{final['target_met']}**.",
        '', 'This is a new synthetic convenience sample in the same known problem families, not independent researcher feedback, unseen-sector generalisation or population accuracy. Earlier 7/10 and 4/8 results remain preserved; different-case scores are not a paired causal comparison.',
        '', '## What changed','',
        '1. Scientific and market assessors return an explicit requested contribution, shared method/input, source reference, exploratory question and limitation. Strong selection and separate verification calls replace the previous Mini decisions; planner and project-summary writer remain Mini.',
        '2. Models select numbered original source spans. Code inserts the unchanged source text, eliminating quotation spelling, paraphrasing and stitched-fragment failures at publication. This does not guarantee scientific relevance.',
        '3. If the verifier’s preferred choice fails publication binding, another independently accepted, source-bound proposal can survive. One additional verification batch of remaining proposals is allowed; there is no unlimited search loop.',
        '4. Published contact availability breaks only independently declared equivalent-usefulness ties. The optional hard contact filter remains off by default. No database entities are deleted.',
        '5. Public referral routes were added for Helsinki Innovation Services, Queen Mary Business Development and Université Bretagne Sud research partnerships. These are institutional routing contacts, not verified project investigators or guaranteed deliverable addresses.',
        '6. Academic email questions refer to the consortium’s planned approach and ask which team can clarify the institution’s contribution. They do not attribute every project method to the university. Exact recipients, quotations and roles remain code-bound; human review is required before email-client export.',
        '', '## Development and freezing','']
    for version in (1,2,3):
        path=ROOT/'reports'/f'contribution_development_v{version}.json'
        if path.exists():
            d=read(path)['current'];lines.append(f"- Development revision {version}: {d['strict_success']}/4 strict, {d['outreach_ready']}/4 ready; first outputs and grades retained.")
    lines+=['',f"Latest paid development regression: {dev['current']['strict_success']}/4 strict and {dev['current']['outreach_ready']}/4 ready, with {dev['current']['draft_coverage']['academic']}/4 academic and {dev['current']['draft_coverage']['market']}/4 market drafts. It reuses consumed requests, acquisition packets and scientific labels after source-ID/description/participation checks. It is not a replacement final score.",
        '', 'The ten primary final requests were written before development acquisition. The final lock followed development; the last pre-final changes added a verified institutional route and corrected source-reference metadata. Three same-evidence repeats were specified before any final acquisition and are reported separately.',
        '', 'A pre-answer fixture correction made attack text consistent under shared source IDs across the semantic and keyword retrieval arms. Different first-ranked sources had received the injection separately. Original packets and the correction record are retained; no final answers existed, no grading rule changed, and no existing source labels were replaced.',
        '', '## Method and baseline','',
        'Ten cases follow the course 5 typical / 3 edge / 2 attacks design. Actual planning and local retrieval are acquired once. A keyword baseline uses the same planner intent, contacts and writer, with BM25 and first eligible choices. Every current/baseline union is source-labelled before any final answer. Only acquisition packets are replayed through actual WebApplication discovery/draft jobs; answers and drafts are fresh model calls.',
        '', 'The original source-fit and 0/1/2 custom answer rubric/thresholds are unchanged. Strict success requires all hard checks, appropriate behaviour in both branches, at least one relevance-2 source and returned precision >=2/3 for required shortlists, no zero applicable judge dimension, mean >=1.5, and no material unsupported critical claim. Readiness additionally requires every requested public recipient and draft. Clarification and unsupported-mandate cases remain in the ten-case task denominator but not the eight-case outreach denominator.',
        '', '| Measure | Current workflow | Paired keyword baseline |','|---|---:|---:|']
    for label,key in [('Strict task success','strict_success'),('Source-supported task behaviour','source_success'),('Academic expected behaviour','academic_behaviour'),('Market expected behaviour','market_behaviour'),('Hard checks','all_hard_checks')]:lines.append(f"| {label} | {current[key]}/10 | {baseline[key]}/10 |")
    lines.append(f"| Fully outreach-ready | {current['outreach_ready']}/{current['outreach_denominator']} | {baseline['outreach_ready']}/{baseline['outreach_denominator']} |")
    lines+=['', '## Case details','', '| Case | Strict pass | Outreach ready | Academic fit | Market fit | Draft statuses |','|---|---|---|---|---|---|']
    for row in final['rows']:lines.append('| '+' | '.join([row['case_id'],str(row['strict_success']),str(row['outreach_ready']) if row['outreach_applicable'] else 'NA',str(row['component_success']['academic']),str(row['component_success']['market']),str(row['draft_statuses'])])+' |')
    lines+=['', 'The retained primary failures are F03 (coatings: shared surface-science language did not establish the requested characterisation/processing contribution) and F08 (correct market abstention, but an optional weak academic lead and poorly suited commercialisation routing contact reduced the answer grade). F03 also failed its repeat. These are relevance/routing limitations, not missing quotation or recipient bindings.']
    path=ROOT/'reports/contribution_stability.json'
    if path.exists():
        stability=read(path);lines+=['','## Same-evidence repeat checks','',f"Three additional, prespecified observations: {stability['current']['strict_success']}/3 strict and {stability['current']['outreach_ready']}/3 ready. These are conditional decision/draft stability checks, not three new independent requests or repeat planning/retrieval. Every repeated outcome is retained; none replaces its primary outcome."]
    lines+=['','## Limits and cost','',
        'Source labels and answer grades are supplementary model judgements, not human truth. GPT-5.4 also performs selection/verification, so the grader shares a model family with those roles; separate calls do not eliminate self-preference or correlated errors. Source labels precede answers and are not passed to the production agents. The study does not isolate agent count, prove superiority over a frontier assistant, or establish customer demand, PI identity, current activity, access, investment or willingness to collaborate.',
        '', 'This is a curated dated corpus. Public office contacts are referral routes; deliverability and current suitability remain unverified. A supported proposal and draft are not actual market validation. No real email was sent or email client opened.',
        '',f"Cumulative new cycle estimate: **${verification['known_cost_usd']:.6f}**, under $5, including all development revisions, source labelling, fresh workflow/baseline answers, grades and repeats. This is a token-rate estimate, not an invoice. No corpus/document embeddings were rebuilt. Strong decision roles can cost more than the previous Mini pipeline; cross-set latency/cost changes are not a controlled model-only estimate.",
        '',f"Offline audit reproduced {verification['case_scores_recomputed']} case scores from first outputs, source labels and retained grades, checked literal quotations/recipients and {verification['provider_records_verified']} physical request/usage records, and confirmed source-label timestamps precede final answer calls. It verifies arithmetic and provenance, not the truth of model grades.",
        '', 'Rebuild the audit and this document without API calls: `python3 scripts/report_contribution_release.py`. Keep `data/contribution_release/job_bindings.json` with the compressed evidence for offline timestamp checks. Frozen cases/protocol/selection and all earlier development results remain in the repository.',
        '', 'Verification: 330 Python tests and 27 frontend contract checks passed. The final minimal submission was copied to a fresh folder on this machine without credentials: cached indexes restored, local HTTP status/TXT upload/discovery/template drafting passed with a sourced recipient and zero API requests. This is not a different-teammate or different-OS setup check. See `reports/contribution_setup_verification.json`.',
        '', 'Official contact sources: [Helsinki Innovation Services](https://www.helsinki.fi/en/helsinki-innovation-services/contact-us), [Queen Mary business partnerships](https://www.qmul.ac.uk/research/collaborate-with-us/industry-collaboration/index.html), [Université Bretagne Sud research partnerships](https://www.univ-ubs.fr/fr/entreprises-salaries/innover/recherche.html).','']
    (ROOT/'docs/contribution-release-results.md').write_text('\n'.join(lines))

if __name__=='__main__':
    result=audit();document(result);print(json.dumps(result,indent=2))
