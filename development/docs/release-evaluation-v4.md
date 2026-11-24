# V4 development comparison and final evaluation

The evaluated V4 code was recorded as a working-tree snapshot at the user's explicit request to continue without committing. Its base commit is `50ef7a0b7e9428419d1b85a0d2e6b77e875cda47`; that commit alone is not the evaluated revision. Source hashes, the preparation manifest, public evidence hashes and archived changes identify the actual execution. No model, prompt, source or budget change was made during either run.

## Full development results

| Measure | A0: single investigator | A1: selective L4 |
|---|---:|---:|
| Technical completion | 10/10 | 10/10 |
| Requested sections / expected clarification or gap | 10/10 | 10/10 |
| Investigation model calls | 50 | 41 |
| Query embedding calls | 18 | 8 |
| Investigation cost | $0.03625758 | $0.01910270 |

Six selected A1 reviews completed, with no output corrections. Verification added $0.00866435. Total development generation/embedding cost was $0.06402463 (129 physical requests). Source quote/note integrity checks passed, but reference integrity does not prove every interpretation or capability.

A separate `gpt-5.4-mini-2026-03-17` judge assessed all twenty anonymised investigation outputs with full retained sources and the six-dimension rubric. Applicability rules were declared before grading: absent recommendation claims do not receive evidence/citation scores, and adequately specified findings do not require unnecessary clarification. Fixed NA entries were enforced by schema. This avoids the earlier NA generation error but cannot eliminate semantic/rubric mistakes.

All twenty grade outputs were valid. Raw model acceptability counts were 7/10 for A0 and 6/10 for A1. The judge still penalised some correct corpus-gap responses as domain mismatch and produced debatable source-maturity/fit judgments. Scores are retained, not silently corrected, and must not be called independent human accuracy or a definitive architecture ranking. L4 was selected before final cases were loaded, on its role separation and lower observed investigation cost, not a claimed quality win.

## Freeze and final run

`reports/release_freeze_v4.json` was written before the six original held-out case contents were loaded for execution. It binds the chosen L4 configuration, same-tools baseline, models, evidence, algorithm hashes and grading policy. Every final request was attempted once per architecture; no failed answer was replaced. The six final prompts are now consumed and must not become tuning data for later expansion or adapters.

| Measure | A0 | A1 |
|---|---:|---:|
| Technical completion | 5/6 | 6/6 |
| Requested sections / expected clarification or gap | 4/6 | 6/6 |
| Investigation model calls | 31 | 27 |
| Query embedding calls | 12 | 5 |
| Investigation cost | $0.02196531 | $0.01304730 |
| Raw supplementary-judge acceptable | 4/6 | 5/6 |

All four applicable selected A1 reviews completed; two final cases required no review. Verification added $0.00588370. Final generation/embedding cost was $0.04089631 across 83 requests. Both source-based judge and its fixed applicability/schema rules were unchanged from development. The twelve final grade outputs were valid; semantic disagreements still require interpretation and human review. The dataset and prompts are curated/source-informed and the sample is small, so these results do not establish general European-market accuracy or statistical significance.

Development grading cost $0.15943905; final grading cost $0.09064740. **All evaluation generation and grading together cost $0.35500739**, below the combined $0.50 ceiling. API usage was known throughout. No paid failures were automatically retried and no real email was sent. Separate browser QA spending is recorded in the web application's ledger, outside these benchmark totals.

## Artifacts and boundaries

Tracked reports: `development_comparison_v4.json`, `judge_development_v4.json`, `final_evaluation_v4.json`, `judge_final_v4.json`, `release_freeze_v4.json`, `release_summary_v4.json`.

Ignored runtime directories preserve raw traces, exact API requests/responses, ledgers, source bundles, source/cost audits, blank human-review templates, private identity mappings, judge prompts/harnesses and code snapshots. Human grade templates remain blank. Models are from the same provider, and their judgments are supplementary rather than independent human validation. Selected-verifier content has not received a separate human usefulness score.

Transport uses the documented exact-request curl bridge necessitated by the tool environment. Budget clocks include HTTP duration plus local replay processing, excluding orchestration waiting. Do not rank uninterrupted application latency from these runs. Later interface checks exercised genuine browser-to-server-to-provider calls separately.

The V4 result remains frozen. Broader databases, new sectors and embedding adaptation are a distinct experimental version. They must use fresh development/training/validation cases and cannot use the six consumed final prompts to select settings. The new version's performance must not inherit V4's scores.
