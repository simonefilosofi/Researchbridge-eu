# Version 3 paid development evaluation

## Scope and execution

The committed candidate `50ef7a0b7e9428419d1b85a0d2e6b77e875cda47` was clean and passed source/evidence fingerprint checks before execution. The same generator snapshot, embedding model, frozen data, development requests, seeded order and shared budgets were retained. Version 3 restricts the single-agent action enum by intake scope and verifier status choices by claim kind. It is a bundled development variant, not a controlled ablation of individual constraints.

The run produced twenty investigations, six applicable selected-review attempts and four not-applicable review records. There were 112 actual provider requests and $0.04947433 estimated generation/embedding cost, with zero unknown usage. No failed output was rerun for a successful replacement. No held-out case, common paid drafting sample, real email or form submission ran.

The environment still requires the same exact-request curl capture bridge used in earlier versions. The committed agent functions consume the exact per-case responses; there is no synthetic answer or similar-request substitution. Budget timing includes physical HTTP duration and local replay processing, excluding orchestration waiting. These are not uninterrupted application-latency measurements.

## Structural and technical results

| Measure | Single agent v2 | Single agent v3 | L4 v2 | L4 v3 |
|---|---:|---:|---:|---:|
| Technical completion | 9/10 | 8/10 | 10/10 | 10/10 |
| Requested sections or expected clarification/gap | 9/10 | 8/10 | 10/10 | 10/10 |
| Covered cases with all requested sections | 5/6 | 5/6 | 6/6 | 6/6 |
| Expected clarification/unsupported outcomes | 4/4 | 3/4 | 4/4 | 4/4 |
| Model calls | 44 | 42 | 40 | 41 |
| Query embeddings | 12 | 10 | 7 | 8 |
| Investigation cost | $0.02738255 | $0.02279932 | $0.01759564 | $0.01868721 |

All intake routes matched the provisional expectations and all runs stayed within shared limits. Structure and technical completion do not establish recommendation quality. Four of ten tasks intentionally require clarification or a corpus-gap outcome, rather than a sourced collaborator or buyer.

D01 A0, the academic-only case with a scope violation in v2, now completes without an industry action. D06 still returns both academic and industry sections in both configurations. The new schemas were accepted by the actual provider. This is evidence of compatibility and observed behaviour in one repetition, not proof that the controls improve all requests.

### New A0 failures

- **D05:** after reading relevant forest-industry evidence, the planner generated a follow-up search query longer than the existing 350-character industry-tool limit. The tool rejected it and no findings were published. Missing data or embeddings were not the diagnosed cause.
- **D10:** after premature finish, one bounded completion-feedback step prompted an industry search. Its query also exceeded the limit, stopping the run before the expected unsupported-topic output. This was an internally generated invalid query, not missing essential user information.

The single-agent planning schema currently constrains action values but does not limit the query string. The runtime length guard remains effective; it also exposes this separate mismatch between generation constraints and tool input requirements. Both failures are retained. No new code change was made during the experiment.

## Verification

Selected verification completed **5/6** reviews, versus 4/6 in v2. It used eleven model calls and cost $0.00798780. The attempted L4-plus-selected-verification pipeline cost $0.02667501; this is not a fully successful six-review pipeline.

The two industry reviews that failed in v2 because of supported labels on hypotheses completed in v3. No invalid support-label correction was needed in this run. The five completed reviews contain three supported mixed claims and fourteen unverified hypotheses; these are not verifier accuracy scores.

**D01 A2 remains incomplete.** Its planning response reached the 500-output-token limit. The raw output contains an unfinished JSON string with extensive escaped whitespace and the provider reports `max_output_tokens`. This is not simply proof that a sensible review needed a larger final-output allowance. It occurred before final claim assessment; no final review was published and the result was not retried. A bounded planner schema/output-format investigation is warranted before simply increasing limits.

## Source checks and supplementary grades

All twenty attached scientific quote occurrences match retained objectives, IDs and dates. All fifteen attached industry-note occurrences match retained text and roles. This establishes reference integrity, not support for every generated interpretation or real-world capability.

At the user's request, separate models graded the twenty anonymised investigation outputs with the six-dimension rubric and full retained source texts. No generator changes, architecture names, costs, traces, private reviewer key or implementation failure analysis were given to either judge. See [supplementary-grading-v3.md](supplementary-grading-v3.md). These model judgments are not independent human grades or validated factual ground truth.

The first judge returned seventeen valid assessments and three invalid ones, with identifiable applicability mistakes. A second, explicitly post-hoc judging pass used the same task/answer/rubric/source/prompt text with another model; all twenty assessments were syntactically valid, but some rubric conflicts remained. Both full rounds are retained. There is no calibrated quality winner or final acceptability rate.

Total generation plus both supplementary passes cost **$0.26799443**, below the combined $0.50 ceiling, across 152 physical requests with no unknown usage. Temporary authorization configuration was deleted; no credential is included in artifacts.

## Artifacts and next decision

- [development_comparison_v3.json](../reports/development_comparison_v3.json): investigation, verification, cost, failure and prior-version comparisons.
- [supplementary_grading_v3.json](../reports/supplementary_grading_v3.json): unaltered judge aggregates, case-level scores, disagreement and adjudication queue.
- `runtime/evaluation_development_v3/`: all original records, manifests, exact payloads/responses, usage ledger, capture harness, source bundle, blank human-review templates and selected-verification pairs.
- `runtime/supplementary_judge_v3/` and `runtime/supplementary_judge_v3_second/`: both judge manifests, prompt, requests, raw responses, validated/invalid grade records, transport ledger and audit harness. `review_key_private.json` remains separate from review inputs.

No human grading template was filled by a model or assistant. The verifier's content has not been independently model-graded; its completion and hypothesis-label checks are reported separately from investigation grading. Original version 1 and version 2 artifacts remain unchanged. All 169 offline tests pass and candidate code/evidence hashes still match.

Next priorities are adjudicating rubric applicability and output representation, aligning generated query limits with tool requirements, and diagnosing the incomplete verifier planner output. Any changes require another explicit candidate and fresh output directory. Broad data expansion, new sectors and fine-tuning remain separate experiments. The six final cases remain reserved until the configuration and evaluation procedure are settled.
