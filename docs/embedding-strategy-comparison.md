# Embedding strategy comparison plan

## Current status — completed expansion experiment

The optional **expanded profile is now implemented and indexed**: 2,095 projects, using one full-abstract vector per project, and 25 industry evidence notes across five bounded themes. Run `python3 scripts/web_app.py --profile expanded`; the default remains the evaluated V4 baseline. The expanded variant does not inherit V4 quality scores. All **205 tests pass**. See [embedding comparison and expanded integration results](embedding-strategy-results.md).

On 32 fresh synthetic known-project recovery queries, full abstracts and sliding windows both recovered 29/32 target projects in the top five; BM25 recovered 32/32. Full abstracts use 2,095 rather than 3,965 vectors. The optional query adapter remains disabled: it did not improve validation. The full expansion experiment cost $0.08157014; browser QA uses a separate ledger. Human content grades and teammate reproduction remain open.

The original preparation/protocol notes below are retained as history; their pending-work statements describe that earlier stage.

Agreed direction: 18 November 2026. Compare representations of the same 2,095-project academic corpus before selecting the expanded application's retrieval strategy. Keep the pretrained embedding model fixed initially. Train a small query adapter only after establishing the representation baseline. Existing V4 code, evidence and results remain frozen.

## Course rationale

The professor's `AIFLLM_09_rag.pdf` distinguishes indexing optimisation on slide 16 (Small-2-Big, sliding windows, summary retrieval, metadata) from embedding optimisation on slide 21 (provider selection, domain fine-tuning and adapters). Slide 22 additionally distinguishes retriever, generator and collaborative fine-tuning. The proposed experiment changes one axis at a time; choosing a representation is not encoder fine-tuning.

Descriptions average 260.1 whitespace-separated words (median 267; middle half 248–281). Since they are short project abstracts rather than full papers, a full-abstract vector is a meaningful baseline. The current agent already expands discovered candidates to full original objectives before generating proposals. This is parent-document expansion, not the precise sentence-level Small-2-Big strategy shown in class.

## Variants

| Variant | Indexed input | Generation evidence | Purpose |
|---|---|---|---|
| Full abstract | Project title plus full objective; one vector per project | Full original objective | Preserve short-document coherence with a simpler index |
| Existing sliding windows | Title plus 220-word window, 35-word overlap | Full original objective after candidate discovery | Test whether finer passage matches improve capability discovery |
| Optional sentence Small-2-Big | Title plus sentence-level unit linked to its parent | Full parent objective | Investigate precise capability misses only if the first comparison justifies it |

Full abstract has 2,095 vectors; the current windows have 3,965 passages. Deduplicate to project IDs before calculating top-k quality. All variants search the same 2,095 candidate projects, use `text-embedding-3-small` at 1,536 dimensions and the same query vectors. Keep country/institution/status filters, original source context, generator and budgets equal. Reuse an embedding only when its model and complete indexed text match. Metadata remain explicit structured fields; do not replace source evidence with generated summaries or inferred capabilities.

Retain BM25 as a lexical baseline. Hybrid retrieval or a different provider is a separate future intervention, not a hidden change inside this comparison. Summary generation is deferred because these documents already resemble summaries. No claim that OpenAI is empirically optimal is made from the lecture.

## Fresh cases and selection

Before observing retrieval results, freeze new query cases and their source IDs. Exclude the original benchmark targets and earlier adapter experiment projects from new labelled seed selection. The six original final prompts remain consumed and cannot select any new setting.

Proposed bounded source-recovery design: 48 previously unused seed projects, each supplying a natural similarity query and a complementary-capability query, with source-sentence justification. Split by project: 24 train, 8 validation and 16 test (96 queries total). Freeze the selected IDs, seed, generation prompt and cases before ranking. Queries must not expose titles, acronyms, organisation names or project IDs. Inspect support and obvious domain distractors before freezing; correct invalid queries before, never after seeing test ranks. These are source-derived known-positive labels, not independently validated collaboration judgments, and other projects can be valid answers.

Use validation to select the production representation: primary known-positive Recall@5, secondary MRR@10, then fewer stored vectors on ties. Also report similarity and capability results separately, Hit@1, source mismatch examples, duplicate-project handling, actual token usage/cost and measured retrieval time. Retrieval timing must exclude artificial transport-orchestration waiting or label it separately. Freeze selection before evaluating the test once; report comparisons without silently choosing a different winner from test scores.

Add a separate small end-to-end development set with grounded leads, domain distractors, unsupported requests and missing-information cases. Evaluate evidence use, citations, clarification/gaps and selected verification, not just seed-project rank. Any separate-model judge remains supplementary. Broader market usefulness still requires humans/stakeholders.

## Adapter experiment

For the selected representation, train the existing regularised residual query adapter on the training split only. Select ridge/strength using validation only; record the adapter hash before test evaluation. Keep document vectors and provider encoder frozen. Compare against unadapted retrieval on the same fresh test set once and retain negative results. Synthetic source-recovery improvements do not establish better real collaboration matching. Keep the adapter disabled unless the predeclared validation and test non-degradation gates pass; human review is still necessary before broader claims. Do not call this full encoder fine-tuning.

## Cost estimate and ceiling

Standard embedding price checked on 18 November 2026: **$0.02 per million input tokens** for [text-embedding-3-small](https://developers.openai.com/api/docs/models/text-embedding-3-small).

The 31 completed indexing requests used 217,998 tokens, costing $0.00435996, and cached 992 new passage vectors. Another 75 relevant passage vectors were reused from V4. One prepared reservation was cancelled before dispatch; unknown paid usage is zero. No complete expanded profile is active.

Extrapolating the measured characters/token ratio gives about $0.015 for a complete full-abstract index and $0.018 for all sliding-window inputs before reuse. Those are estimates, not exact token counts; source mix and titles affect tokenisation. Allow **$0.03–$0.06 total for the two indexing variants**, including already-paid cached work and query embeddings. BM25 and standard-library adapter fitting incur no model API charge; synthetic query generation and answer/judge calls do.

Allow roughly **$0.15–$0.50** for bounded query generation and model-based checks, depending on how many grounded-answer and supplementary judge samples are included. Keep the existing **$0.75 combined ceiling** for the new expansion experiment, including its already-spent $0.00436; it is not an additional ceiling per stage. Reserve before dispatch, retain actual usage and failures, and stop before the next request if its reservation would exceed the ceiling. No automatic retries or provider/model substitutions.

This budget excludes prior V4 evaluation charges, the user's unrelated app use, taxes and account-specific billing. It is an engineering estimate and spending control, not a promise to consume $0.75. Adding other providers or full encoder fine-tuning would need a separate design and estimate.

## Time estimate

These are planning estimates, not measured completion times:

| Work | Estimated elapsed effort |
|---|---|
| Build both representations and reusable ranking/evaluation code | 45–90 minutes |
| Prepare and inspect fresh cases; run and analyse baseline comparison | 45–90 minutes |
| Final checks, reports and configuration integration | 30–60 minutes |
| Optional adapter experiment after representation selection | Additional 1–2 hours |

Expect about **2–4 hours for the first defensible comparison**, plus **1–2 hours for the optional adapter**. The actual embedding HTTP work should take minutes to tens of minutes under normal access; case quality, implementation and analysis dominate. Rate limits, model errors and environment transport can extend elapsed time. New sector source research and its full end-to-end evaluation are separate from this embedding-only estimate.

## Implementation order

1. Freeze fresh source-recovery cases and the comparison protocol.
2. Build full-abstract index and complete/reuse the sliding-window cache separately.
3. Evaluate on development/validation; inspect failures and select representation.
4. Train/select adapter only on train/validation if included.
5. Freeze settings and evaluate fresh test once; record limits and actual costs.
6. Activate the expanded profile only after index completeness, citation/source checks, routing and outreach controls pass. Keep baseline V4 available.

No new API requests were made to write this plan. The partial cached index remains held until execution resumes under the comparison design.
