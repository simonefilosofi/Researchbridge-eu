"""Export and analyse the completed benchmark without new API calls."""
import argparse,collections,csv,datetime as dt,gzip,hashlib,json,math,tempfile
from pathlib import Path
try:
    from . import benchmark_market as b
except ImportError:
    import benchmark_market as b

def wilson(k,n,z=1.96):
    if not n:return None
    p=k/n;den=1+z*z/n;centre=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,centre-half),min(1,centre+half)]
def collect():
    b.checked();dev=b.read(b.RUN/'development_summary.json');final=b.read(b.RUN/'final_summary.json');selection=b.read(b.RUN/'selection.json');records=b.ledger().records()
    if len(dev['rows'])!=30 or len(final['rows'])!=30:raise ValueError('Need all 60 architecture/case outcomes, including failures.')
    phases=collections.defaultdict(lambda:{'requests':0,'estimated_usd':0.0,'provider_seconds':0.0})
    for r in records:
        phase=r['run_id'].split(':')[0];phases[phase]['requests']+=1;phases[phase]['estimated_usd']+=r.get('estimated_cost_usd') or 0;phases[phase]['provider_seconds']+=r.get('seconds') or 0
    if abs(sum(x['estimated_usd'] for x in phases.values())-b.ledger().summary()['estimated_known_cost_usd'])>1e-9:raise ValueError('Cost accounting mismatch')
    first_final=min(dt.datetime.fromisoformat(r['started_at']) for r in records if r['run_id'].startswith('answer:H'))
    if dt.datetime.fromisoformat(selection['created_at'])>=first_final:raise ValueError('Selection was not frozen before final execution')
    label_timing={}
    for split in ('development','final'):
        ids={c['id'] for c in b.cases(split)}
        latest=max(dt.datetime.fromisoformat(b.read(b.RUN/'qrels'/(cid+'.json'))['created_at']) for cid in ids)
        first=min(dt.datetime.fromisoformat(r['started_at']) for r in records if r['run_id'].startswith('answer:') and r['run_id'].split(':')[1].split('-')[0] in ids)
        label_timing[split]=latest<=first
    if not all(label_timing.values()):raise ValueError('Labels were edited after answer generation')
    frozen=b.read(b.ROOT/'reports/release_freeze_v4.json');changed=[p for p,h in frozen['code_hashes'].items() if b.sha(b.ROOT/p)!=h]
    if changed:raise ValueError('Original V4 source changed: '+str(changed))
    for report in (dev,final):
        for arm,s in report['summary'].items():
            s['joint_pass_wilson_interval']=wilson(s['joint_success'],s['cases'])
            s['assessment_and_draft_cost_per_task_usd']=s['estimated_cost_usd']/s['cases']
    diagnostics=b.read(b.RUN/'diagnostics.json');qrel_audit=b.read(b.ROOT/'reports/market_benchmark_source_audit.json')
    result={'created_at':b.now(),'selected_architecture':selection['selected_architecture'],'development':dev['summary'],'final':final['summary'],'final_cases_consumed':True,'scope':'Market matching/outreach only; academic work is executed but not assigned new quality accuracy scores.','case_distribution_per_split':{'typical':5,'edge':3,'attack':2},'ledger':b.ledger().summary(),'cost_by_phase':dict(phases),'selection_frozen_before_final':True,'labels_frozen_before_generation':label_timing,'original_v4_files_unchanged':len(frozen['code_hashes']),'diagnostics':diagnostics,'source_audit':{'sample_size':qrel_audit['sample_size'],'agreements':qrel_audit['agreements'],'independent_human_review':False},'business_focus':b.read(b.DATA/'business_focus.json'),'limitations':['Twenty synthetic/source-informed cases, not independently authored customer requests.','Pooled model relevance labels and same-provider supplementary judging; no independent human ground truth.','Purposive assistant audit contains a relevance disagreement; no label silently corrected.','Grading-only schema/context/interpretation changes were made during development, uniformly regraded before final; all earlier responses retained.','Numerical grades with unverifiable/contradictory critical-assertion quotations are retained and flagged; those answers do not earn joint passes.','One source-labelling request was repeated accidentally; first response used and both costs retained.','Precision/ranking estimates concern judged retrieved pools; no exhaustive corpus recall claim.','Fixed architecture execution order and stochastic provider defaults; two repeats/regrades do not establish statistical stability.','Nominal Wilson intervals are illustrative small-sample bounds, not population guarantees for these curated cases.','No actual outreach, customer study, willingness-to-pay result, partner interest or market validation.']}
    b.write(b.ROOT/'reports/market_benchmark_summary.json',result)
    fields=['split','case_id','kind','sector','arm','execution_status','source_labelled_success','judge_acceptable','judge_needs_adjudication','joint_success','precision_at_3','returned_precision','hit_at_3','mrr_at_3','ndcg_at_3','model_turns','estimated_cost_usd','seconds','output_words']
    with (b.ROOT/'reports/market_benchmark_cases.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for split,report in [('development',dev),('final',final)]:
            for row in report['rows']:
                out={k:row[k] for k in fields if k in row};out.update(split=split,**{k:row['retrieval_metrics'][k] for k in ['precision_at_3','returned_precision','hit_at_3','mrr_at_3','ndcg_at_3']},model_turns=row['cost']['model_turns'],estimated_cost_usd=row['cost']['estimated_cost_usd']);w.writerow(out)
    b.write(b.DATA/'consumption.json',{'final_cases_consumed':True,'policy':'Do not tune future prompts, embeddings or sector selection on these final outputs. Use new held-out cases for later experiments.','selection':selection,'created_at':b.now()})
    return result

def export():
    files=[]
    for kind in ('pools','qrels','outputs','grades','repeats','order_regrades','grades_initial','grades_schema_only','grades_exact_quote','order_regrades_schema_only','ledger','requests','responses'):
        for p in sorted((b.RUN/kind).glob('*.json')):files.append((kind,p.name,b.read(p)))
    for p in sorted(b.RUN.glob('*.json')):files.append(('metadata',p.name,b.read(p)))
    path=b.DATA/'results.jsonl.gz'
    with path.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as out:
        for kind,name,data in files:out.write((json.dumps({'kind':kind,'name':name,'data':data},ensure_ascii=False)+'\n').encode())
    # Source snapshots explain the earlier grading-only amendments without requiring a commit.
    snapshots=b.DATA/'grading_harness_history.jsonl.gz'
    with snapshots.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as out:
        for p in sorted(b.RUN.glob('benchmark_market_*.py')):out.write((json.dumps({'name':p.name,'source':p.read_text()})+'\n').encode())
    manifest={'created_at':b.now(),'records':len(files),'archive':path.name,'sha256':b.sha(path),'case_pools':len(list((b.RUN/'pools').glob('*.json'))),'answers':len(list((b.RUN/'outputs').glob('*.json'))),'grades':len(list((b.RUN/'grades').glob('*.json'))),'includes_prior_grading_passes':True,'contains_api_keys':False,'raw_provider_requests_responses':'Included as JSON payloads and returned model bodies without authentication headers; all user tasks are synthetic and source contacts are public.'}
    b.write(b.DATA/'results_manifest.json',manifest);return manifest

def restore(destination):
    destination=Path(destination)
    if destination.exists() and any(destination.iterdir()):raise ValueError('Restore only into an empty directory.')
    manifest=b.read(b.DATA/'results_manifest.json');archive=b.DATA/manifest['archive']
    if b.sha(archive)!=manifest['sha256']:raise ValueError('Archive hash mismatch.')
    count=0
    with gzip.open(archive,'rt') as f:
        for line in f:
            row=json.loads(line);kind=row['kind'];name=row['name']
            if not name.endswith('.json') or Path(name).name!=name or not kind.replace('_','').isalnum():raise ValueError('Invalid archive path.')
            path=destination/name if kind=='metadata' else destination/kind/name
            b.write(path,row['data']);count+=1
    if count!=manifest['records']:raise ValueError('Restore count mismatch.')
    return {'records_restored':count,'destination':str(destination)}

def markdown(result):
    r=result;parts=['# Expanded-market benchmark results','',f"Completed {r['created_at']}. Ten development cases and ten fresh final cases, each with five typical requests, three edge cases and two attacks. All three approaches received identical source pools. **The development-selected configuration is {r['selected_architecture']}.**",'', 'This is a task-specific market matching/outreach benchmark. New academic matching accuracy is not measured here. The original V4 experiment is unchanged.','']
    for split in ('development','final'):
        parts += ['## '+split.title(),'','| Approach | Technical completion | Source-labelled task passes | Supplementary judge acceptable | Strict joint passes | Needs judge adjudication |','|---|---:|---:|---:|---:|---:|']
        for arm,s in r[split].items():parts.append(f"| {arm} | {s['technical_completion']}/10 | {s['source_labelled_success']}/10 | {s['supplementary_judge_acceptable']}/10 | {s['joint_success']}/10 | {s['judge_needs_adjudication']}/10 |")
        parts+=['','Source-labelled task passes use a separate-model pooled relevance label plus deterministic constraints. Strict joint passes additionally require acceptable supplementary judging. A flagged judgment is unresolved, not independent proof that the agent is wrong. No metric here is human-validated accuracy.','', '| Approach | Typical P@3 | Typical hit@3 | Typical MRR@3 | Typical nDCG@3 | Model turns | Assessment + draft USD | Median assessment + draft seconds |','|---|---:|---:|---:|---:|---:|---:|---:|']
        for arm,s in r[split].items():
            nums=[s[k] for k in ['mean_pooled_precision_at_3','mean_pooled_hit_at_3','mean_pooled_mrr_at_3','mean_pooled_ndcg_at_3']]
            parts.append('| '+arm+' | '+' | '.join('NA' if x is None else f'{x:.3f}' for x in nums)+f" | {s['model_turns']} | ${s['estimated_cost_usd']:.5f} | {s['median_wall_seconds']:.2f} |")
        parts+=['','Ranking means above cover the five typical requests only. Precision@3 divides by three; short precise shortlists can have low P@3 despite high returned precision. nDCG uses partial relevance; hit/MRR require a label-2 match. No exhaustive recall claim.','']
    selected=r['final'][r['selected_architecture']];parts+=['## Interpretation','',f"The selected configuration achieved **{selected['source_labelled_success']}/10 source-labelled final task passes and {selected['joint_success']}/10 strict joint passes**. The predeclared 8/10 joint-pass aspiration was "+('met.' if selected['joint_success']>=8 else '**not met**. A broad autonomous launch is not supported.'),'','The purpose of this experiment is to test the complete market workflow, including failure handling. Technical completion and a valid email address do not establish relevance. Different ranking, task-success and judge outcomes must be discussed separately. The final set is now consumed and cannot select later prompts, embeddings or a new architecture.','', '## Cost and reproducibility','',f"Total new API cost, including all source labelling, generation, drafting, repeated diagnostics and every earlier grading pass: **${r['ledger']['estimated_known_cost_usd']:.8f} estimated**, below the ${r['ledger']['ceiling_usd']:.2f} ceiling. {r['ledger']['physical_provider_attempts']} physical requests; {r['ledger']['unknown_or_interrupted_attempts']} uncertain requests. Costs are standard token-rate estimates, not an invoice.",'','| Phase | Physical requests | Estimated USD |','|---|---:|---:|']
    for k,v in r['cost_by_phase'].items():parts.append(f"| {k} | {v['requests']} | ${v['estimated_usd']:.6f} |")
    parts+=['','Shared retrieval preparation, source annotation and grading are evaluation costs, separately identified above. The architecture table reports only its assessment/draft cost. Baseline retrieval is not literally free: it shares measured preparation and uses the same academic query embeddings. Repeated requests never replace the original task outputs.','', '## Review and limitations','']
    parts += ['- '+x for x in r['limitations']]
    parts+=['',f"The implementing assistant purposively reviewed {r['source_audit']['sample_size']} source-label examples; {r['source_audit']['agreements']} agreed with its interpretation. This is not an independent, random or representative human validation sample. Disagreement remains recorded.",'','The grading history explains missing-answer schemas, ambiguous critical-claim terminology, omitted project metadata and exact-quote parsing issues. All corrections were made during development, applied to the entire development set, and frozen before final outputs. Prior grades and all paid costs remain available.','', '## Business focus and presentation','', 'The provisional launch focus, recorded before final execution, is **European forest-monitoring partner discovery for university innovation teams**. A precise development example motivates this focus; it does not validate sector-wide performance or willingness to pay. The forestry-specific market corpus still needs deliberate curation. Investors are a secondary route, not the initial universal product promise.','', 'See [business proposition](business-focus-and-pitch.md), [method and slide mapping](market-benchmark-method.md), [machine-readable summary](../reports/market_benchmark_summary.json), [all per-case results](../reports/market_benchmark_cases.csv) and [source audit](../reports/market_benchmark_source_audit.json).','', '## Repeat or inspect without paying','', 'The portable result archive retains twenty source pools, twenty source-label sets, sixty architecture outputs, the final twenty grading packets and earlier development grading passes. Restore into a new empty directory with `python3 scripts/report_market_benchmark.py restore --destination /tmp/researchbridge-benchmark-inspection`. Inspect the JSON files or read the CSV without any API connection.','', 'For a fresh execution, use a separate clean checkout/runtime directory, restore the academic and market indexes described in the README, and run:', '', '```sh','python3 scripts/benchmark_market.py freeze','python3 scripts/benchmark_market.py retrieve','python3 scripts/recover_market_benchmark_labels.py','python3 scripts/benchmark_market.py execute','python3 scripts/benchmark_market.py diagnose','python3 scripts/benchmark_market.py select','python3 scripts/benchmark_market.py retrieve --split final','python3 scripts/recover_market_benchmark_labels.py --split final','python3 scripts/benchmark_market.py execute --split final','python3 scripts/report_market_benchmark.py report','python3 scripts/report_market_benchmark.py export','```','', 'Re-execution spends API credits up to the declared ceiling and produces stochastic outputs; it cannot recreate identical model samples. To evaluate a changed system fairly, author new final cases and use a new experiment version rather than consuming these final cases again. Never commit `.env` or ignored raw runtime state.','']
    diagnostic_path=b.ROOT/'reports/market_benchmark_failure_analysis.json'
    if diagnostic_path.exists():
        diagnostic=b.read(diagnostic_path)
        empty=diagnostic['by_arm']['single']['final_empty_market_shortlists']
        parts += ['','## Failure analysis and next experiment boundary','',f"The development-selected single investigator returned no market shortlist in **{empty}/10 final cases**. Available evidence was not selected in several cases; embedding more data has not been shown to solve that problem.",'','Specialists found a grade-2 match in all five typical final requests, but weak additional matches, hard constraints and some grading disagreements prevented a broad win. Retrieval-only achieved more strict final joint passes than either AI approach; multi-agent superiority is not established.','', 'H02, the new forestry case, did not meet the strict source-labelled shortlist gate under any approach. The focus remains a hypothesis selected before final execution. Keep the live portal default separate from the development-selected benchmark arm; no configuration was silently deployed from these results.','', 'All final outputs preserved IDs, the description/email gate, injection-marker exclusion, lack of automatic approval and draft-recipient binding. These are engineering checks, not deliverability or market-validation scores. The country constraint failed for retrieval and specialists on H07; an empty single-investigator answer satisfies that constraint vacuously and is still not successful. Missing-detail cases failed the explicit clarification requirement.','', 'See [stage-level diagnosis](../reports/market_benchmark_failure_analysis.json). No comparison against a stronger general-purpose model without retrieval was conducted. The benchmark does not establish that RAG or multiple agents beat a frontier LLM. Later changes need a new experiment and fresh final cases.','']
    (b.ROOT/'docs/market-benchmark-results.md').write_text('\n'.join(parts))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['report','export','restore']);parser.add_argument('--destination',type=Path,default=b.RUN);args=parser.parse_args()
    if args.action=='report':r=collect();markdown(r);print(json.dumps({'selected':r['selected_architecture'],'known_cost_usd':r['ledger']['estimated_known_cost_usd'],'final':r['final']},indent=2))
    elif args.action=='export':print(json.dumps(export(),indent=2))
    else:print(json.dumps(restore(args.destination),indent=2))
if __name__=='__main__':main()
