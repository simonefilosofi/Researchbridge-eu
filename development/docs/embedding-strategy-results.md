# Embedding representation comparison results

Completed 18 November 2026. **Full-abstract embeddings were selected from validation before test scoring.** They recover the known-positive project in the top five as often as windows on the fresh test and use about 47% fewer indexed vectors. **BM25 performs better on this source-derived query set**, so this experiment does not establish that dense retrieval is superior. The query adapter remains disabled.

## Design and freeze

Both representations search exactly the same 2,095-project ENGAGE-inclusive corpus. Full abstracts use one title-plus-complete-objective vector per project; windows use title plus 220-word passages with 35-word overlap. Both use `text-embedding-3-small`, 1,536 dimensions and the same cached query vectors. Project ranks deduplicate passage hits by maximum similarity. Generation, when performed in the separate application smoke checks, reads full original objectives.

A fixed-seed sample selected 48 previously unused seed projects, including twelve eligible ENGAGE projects. The entire original 250-project pilot (which also contains the prior adapter seeds) was excluded from seed selection. Candidate documents remain indexed for all 2,095 projects. Each seed supplied one synthetic similarity and one complementary-capability query: 96 queries total. Project-disjoint partitions have 24 train, 8 validation and 16 test projects (48/16/32 queries). Generation saw full original objectives with sentence provenance, independent of either layout. All six query-generation batches passed structural validation without correction calls.

The protocol, cases and code were frozen before any ranks. Validation selected dense representation by known-positive Recall@5, then MRR@10, then fewer vectors. BM25 was a separate lexical baseline, not an eligible dense representation. No test result was used to replace the selected representation. The regularised query adapter was fit on train and selected on validation before the same fresh test was opened; document vectors and provider encoder remain frozen.

See `data/expanded/strategy_protocol.json`, `strategy_query_specification.json`, `strategy_queries.json` and `strategy_selection.json`. Original V4 final prompts were not used to select any new setting. These new 32 test queries are now consumed; preserve results and use a new final set for later adaptive interventions.

## Results

Validation (16 queries): full and windows both achieved 14/16 top-five and 12/16 rank-one. MRR@10 was 0.8125 for full abstracts and 0.8099 for windows. Full abstracts were selected on that predeclared secondary criterion. BM25 recovered all 16 at rank one. The adapter selected ridge 10 and strength 0.25 but did not improve validation MRR.

| Fresh test strategy | Known-positive rank one | Known-positive top five | MRR at 10 |
|---|---:|---:|---:|
| Full-abstract embeddings | 25/32 | 29/32 | 0.824 |
| Sliding-window embeddings | 24/32 | 29/32 | 0.808 |
| BM25 full abstracts | 31/32 | 32/32 | 0.979 |
| Full abstract + query adapter | 25/32 | 30/32 | 0.826 |

Full abstracts use **2,095 vectors**; windows use **3,965**. Both dense methods recover all 16 similarity seeds in the top five, but only 13/16 complementary-capability seeds. The three misses concern a fermentation scale-up method, geospatial analysis in a history project and an agricultural time-series/data-processing architecture. Generic capability wording can retrieve other plausible methods while missing the source seed; that is not automatically a useless recommendation.

The adapter's test top-five result improves by one query, but validation did not improve and its MRR change is tiny. Keep it disabled. It is a learned query adapter, **not full encoder fine-tuning**. Sentence-level Small-2-Big has not been run. Both dense layouts missed the same three top-five seeds while BM25 recovered them; do not claim those observations prove another representation is needed or tune it on these consumed test results.

The BM25 result is a useful negative finding for a dense-only justification. These generated queries often retain distinctive technical vocabulary, favouring lexical recovery. One labelled seed is not an exhaustive relevance set. An independent set of real user queries with multiple human-labelled relevant and irrelevant projects is needed to assess general semantic and collaboration value. Hybrid retrieval is a possible future experiment with a fresh freeze, not a post-hoc replacement winner here.

## Expanded application profile

The explicit expanded profile now makes the selected full-abstract index available to the same scientific investigator, coordinator and source-bound verifier. The baseline V4 remains the default, and its original 36 algorithm source hashes are unchanged. A scoped profile context installs the expanded factories and allowed sectors under one application-wide lock, restoring the baseline settings afterwards. The app serialises worker operations; no profile-global mutation can overlap another worker/API operation in the same process. This is a local prototype configuration mechanism, not parallel multi-user deployment infrastructure.

```sh
python3 scripts/web_app.py --profile expanded
# Original evaluated configuration remains available:
python3 scripts/web_app.py --profile baseline
```

The expanded profile uses 25 curated industry notes from 16 retained primary sources across five bounded themes: the original heat-pump servicing and forest inventory domains, plus hybrid-work/HR organisational workflows, entrepreneurship/technology-transfer co-creation, and science-policy brokerage. The three additions have problem, existing-solution, adoption-constraint and organisation notes. Vendor and institutional service descriptions are self-reports; policy guidance and survey perceptions are not customer demand. The science-policy survey notes retain their non-representative-sampling limitation. The other proposed sector names remain a roadmap, not implemented industry coverage.

Application history and contact records remain separate from evidence indexes. Reviewed academic contacts are still institution/unit routing leads, not verified project investigators. Industry-role contact automation remains narrow; the new notes do not fabricate recipient emails. User edits, exact-message approval and mock-only submission controls remain in place.

## Expanded development checks and preserved failures

The first fresh six-case expanded smoke run passed 2/6 structural checks: the model omitted the scientific-task field on industry-only requests beginning “I study…”, causing unnecessary clarification. The expanded profile now preserves that literal statement without inventing methods, resources or outcomes; the old V4 parser remains untouched. A six-case regression then passed 5/6, including academic discovery, unsupported-topic gap and clarification; three selected reviews completed. The policy case retrieved/read suitable evidence but its final model output exhausted the unchanged 1,400-token allowance inside an unbounded question string.

The expanded final schema now limits validation questions to three or four single-line strings of at most 240 characters and unknowns to at most four strings of at most 220 characters. It retains the same inexpensive model and 1,400-token final allowance. A three-theme targeted regression completed the two other themes with reviews; the policy attempt was interrupted by the private transport worker waiting for acknowledgement. The captured paid response was reconciled from its exact payload/response and retained as an unconsumed orphan; no unknown billing remains. A separately recorded policy-only development check then completed its proposal and selected verification.

Preserve every report and raw failure: `expanded_system_development.json`, `_v2.json`, `_v3.json` and `_v4.json` refer to **iterations of these expanded development checks**, not replacements for the original V4 release. Do not combine best outcomes from different revisions into a claimed 6/6 final benchmark. These checks establish integration/control behaviour, not independent content accuracy. A separate human or supplementary-model content grade for the expanded system has not been completed.

The live browser academic test found Mannheim's Fair Competition in App Markets project, completed selected verification and displayed the researched institutional contact routes with roles, sources and recheck dates. One verifier label overclassified a plan-based proposed contribution as contradicted; keep that visible as a model-judgment limitation. Browser workflow proof is separate from the retrieval benchmark. The user restarted with the final output-bound changes. A fresh live science-policy request then failed because the model attempted to read an industry source ID not returned by that investigation’s search. The source-access control blocked the read and the interface displayed the incomplete outcome. This additional failure is retained, not retried or counted as success. It confirms a remaining planner-reliability issue despite passing development checks. See the [browser failure screenshot](expanded-interface.png).

## Costs and artifacts

The combined experiment ledger records **$0.08157014 across 262 physical requests**, under the $0.75 ceiling, including the earlier partial indexing, synthetic query generation, both complete indexes, the small industry-note index and all expanded smoke/regression calls. Unknown provider usage is zero. One paid orphan response is included in cost although not consumed by an investigation; two reservations cancelled before dispatch are preserved separately and are not charged as physical requests. Browser QA uses its separate application ledger.

Raw exact requests/responses, usage records, cancelled-reservation audit and the orphan-response reference are under ignored `runtime/expansion_experiment/`; per-case source-bound runs are under ignored `runtime/expanded_system_development*`. Tracked reports preserve validation/test ranks, per-kind results, adapter uncertainty and development failures. No real emails, commits or public deployment occurred.

Reproduction uses the same retained corpus and local caches; provider-dependent commands cost money if cached content is missing. The comparison script refuses to overwrite measured reports or rerun a frozen test into the same output path. See [the design and cost plan](embedding-strategy-comparison.md). New data should receive a separate selection/evaluation, not silently overwrite these scores.

## Follow-up source-selection controls

A separately frozen follow-up implemented discovered-ID schema constraints and ran eight fresh development cases plus supplementary Mini grading. Structural completion was 8/8 and model acceptance 7/8; an unsupported academic durability assertion and verifier false positive remain. This does not replace the earlier failures or alter embedding scores. See [new results and source audit](source-selection-regression.md).
