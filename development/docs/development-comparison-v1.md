# First paid development comparison

The predeclared development comparison has now run with real OpenAI responses. Data, case prompts, models, agent code and budgets stayed fixed at committed revision `115d27fa65c13333155d9e69d9c9c96a7f653581`. No failed output was rerun to obtain a better answer. No held-out case was executed.

The run contains 20 investigations (10 per architecture), six applicable paired verification reviews and four not-applicable review records. Estimated total standard-token cost: **$0.04791528**, across **108 physical provider requests**, with no unknown usage and a $0.50 ceiling.

## What the numbers establish

| Measure | A0: single agent | A1: selective L4 |
|---|---:|---:|
| Development cases attempted | 10 | 10 |
| Routing matches the provisional expectation | 10/10 | 10/10 |
| Within shared limits | 10/10 | 10/10 |
| Technical completion | 9/10 | 10/10 |
| Requested sections present or expected clarification/gap | 8/10 | 9/10 |
| Covered requests with all requested sections | 4/6 | 5/6 |
| Expected clarification/unsupported-topic outcomes | 4/4 | 4/4 |
| Generation-model calls | 38 | 39 |
| Query-embedding calls | 10 | 7 |
| Estimated cost | $0.02019305 | $0.01680753 |

“Requested sections present” is a structural measure: a scientific lead, an industry hypothesis, both when requested, or appropriate clarification/evidence-gap output. It is **not** factual accuracy, recommendation usefulness or the rubric’s acceptable-case score. Those require source-based reviewer judgments. Do not quote these percentages as product accuracy or general superiority. This is one small source-informed development repetition, not the final benchmark.

A0’s lower technical-completion count includes an output-parser failure; it must not be interpreted purely as worse research reasoning. Report that failure as part of the current stack, alongside both raw architecture costs. The modest cost difference is observed in this sample; no statistical or general cost-effectiveness claim is made.

## Diagnosed failures

**D04, single agent:** the provider returned two identical completed assistant messages, each containing a valid structured JSON decision. The common client concatenated their text, producing two adjacent JSON objects; `json.loads` raised `Extra data`. The underlying decision was to search the correct heat-pump sector. This is a formatting/client-adapter failure, retained without retry. A safe follow-up could accept exact duplicate structured messages while rejecting conflicting ones, but that change has not been made during this baseline.

**D06, single agent:** the request asked for academic and industry investigation. Its planner performed academic searches/read actions and finished without an industry tool call. A scientific lead was returned; the industry section stayed empty.

**D06, L4:** both specialists were invoked. The industry specialist read problem, existing-solution and organisation notes but omitted an adoption constraint, then finished. The source-completeness guard correctly withheld an opportunity. A relevant constraint existed in the frozen corpus; this is an evidence-selection/completion miss, not proof that no industry application or market exists.

These results point to controlled follow-ups on structured-output handling and completion gates, before paying to expand data or fine-tune embeddings. Preserve this baseline and preregister each change rather than rewriting its results.

## Selective verification

Six selected A1 proposals were reviewed successfully; four clarification/unsupported-topic cases required no review. The additional verification stage used 14 model calls and cost **$0.01091470**. Combined A1 investigation plus selected verification cost **$0.02772223**; the A1 discovery outputs were reused, not regenerated or charged twice.

The verifier assessed 20 enumerated claims: three supported and 17 unverified. **Sixteen claims were future hypotheses that the schema does not allow to be marked supported.** Consequently, the unverified proportion is neither a verifier-accuracy metric nor evidence that 85% of proposals are bad. Two bounded output corrections were required. Independent review must assess whether warnings identify useful factual/prerequisite issues or merely restate that an activity is proposed.

Verification does not revise the original proposal or grant outreach approval. An unsupported original assertion remains unsupported even when a later warning identifies it. Its incremental value and cost must be assessed separately from A0/A1 discovery quality.

## Evidence integrity and timing

All 18 attached scientific quote occurrences match the retained objectives/IDs/dates. All 12 attached industry-note occurrences match retained text/hashes and role types. These checks establish evidence-link integrity by construction, not support for every generated rationale, scientific suitability, demand or current real-world availability.

Direct Python networking is blocked in the tool environment. The exact prepared request payloads were sent to the real API via curl, and their exact responses were processed through the unchanged committed agent functions. Captures are isolated per case/arm; no response was borrowed from another case or fabricated. The transport adapter and its hash are retained for audit. Shared call/tool/embedding limits were retained; the instrumented deadline clock included accumulated physical HTTP durations plus local replay processing, excluding orchestration waiting.

This is **not an uninterrupted live application-latency measurement**. Physical request durations and local processing are retained, but do not use them to rank end-to-end service speed. Provider usage/cost records correspond to actual paid requests. Original failures and both bounded correction attempts are retained. Credentials were removed from temporary transport configuration after completion and are not included in artifacts.

Pricing uses the recorded standard public [nano rates](https://developers.openai.com/api/docs/models/gpt-5.4-nano) and [small-embedding rates](https://developers.openai.com/api/docs/models/text-embedding-3-small), checked during execution. Estimates are not account-specific invoices.

## Where to find results and review packets

Tracked summary: [development_comparison_v1.json](../reports/development_comparison_v1.json).

Full ignored artifacts: `runtime/evaluation_development_v1/`:

- `execution_manifest.json`, `config.json`: committed revision, settings, source hashes, order and transport/timing declaration.
- `Dxx-A0.json`, `Dxx-A1.json`, `Dxx-A2.json`: raw traces and normalised results; A2 includes the exact A1 parent hash.
- `api_capture/`, `provider_ledger/`, `capture_harness.py`: exact requests/responses, reported usage, reservations, timing and transport audit code. No credentials.
- `analysis_summary.json`, `citation_audit.json`: structural/cost analysis and reference checks.
- `review_packets_discovery.json`, `grading_template_discovery.json`: 20 anonymised investigation outputs and blank rubric fields.
- `source_review_bundle.json`: retained public objectives, participants and curated industry notes needed to inspect claims.
- `review_packets_verification.json`: six before/after selected reviews; presence of verification cannot be blinded.
- `review_key.json`: identity mapping; withhold from the reviewer until their first judgments are saved.

Give a teammate the discovery packet, blank discovery grading template, source bundle and the [evaluation rubric](evaluation-protocol.md). Keep the key, cost tables and this failure analysis separate until their first grading pass to reduce priming. Grade the six paired verification examples separately, distinguishing factual checking from hypothesis usefulness. Four not-applicable A2 records are accounting records, not four independent extra answers to grade.

No new draft or real email/form submission was performed. The common paid draft samples remain a separate workflow stage. Existing approval/version/duplicate/recovery controls remain tested. All 158 backend tests still pass; source and prepared evidence fingerprints match.

## Next decision

Obtain the independent quality grades first, then select at most one or two controlled improvements. The clearest candidates are duplicate-structured-message handling and evidence/completion checks for every requested role. Do not assume more projects, sectors, a stronger model or fine-tuning will fix these particular misses. The six held-out final cases remain reserved until settings are frozen after development.


## Subsequent development, separate from this baseline

A source-based internal review and uncommitted version 2 candidate are documented in [development-review-v2.md](development-review-v2.md). Its parser and completion-feedback regressions pass offline. It has not run a fresh paid comparison; the original failures, costs and independent-grading status above are unchanged. The active preparation manifest is now `evaluation_freeze_manifest_v2.json`; the original manifest remains preserved.
