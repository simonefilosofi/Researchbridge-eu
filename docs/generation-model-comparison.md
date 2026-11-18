# Nano versus Mini: paired development comparison

Completed 18 November 2026. **Keep Nano as the production default for this prototype.** Mini matched one more controlled claim, but completed fewer end-to-end workflows and cost more in this small run. This is a configuration decision for the current pipeline, not proof that Nano is generally more capable.

## Frozen baseline and comparison

The expanded application baseline was committed at `5601488` before this work. The [new protocol](../data/expanded/model_comparison_protocol.json) freezes its code/evidence hashes, model versions, requests, expected controlled-claim labels, limits, grade prompt and selection rule before the first paid request. The comparison harness is a separately hashed working-tree addition; no commit was made during execution.

Both arms use the same 2,095-project full-abstract index, frozen embeddings/provider, 25 industry notes, source-ID constraints, requested-attribute checks, material-part verification and selective L4 workflow. The query adapter remains disabled. One arm uses `gpt-5.4-nano-2026-03-17` for investigation and selected verification; the other uses `gpt-5.4-mini-2026-03-17` throughout. Both retain the same prompts, output allowances and execution limits: discovery 10 model calls/12 tools/6 embeddings/2 delegations with 120 seconds; selected verification 4 model calls/3 tools/2 embeddings with 90 seconds, plus the unchanged per-role limits.

There are three fresh end-to-end requests, paired across models: water-pollutant biosensors and pilot versus achieved deployment; independently validated solid-state battery lifetime and accessible data; European invention-to-industry matching with comparators and constraints. Six fresh controlled claims concern NIAGARA (101082015) and SEATBELT (101069726): two source-stated targets/plans, two mixed claims with unsupported data-access/outcome assertions, and two explicit numeric/location contradictions. Manual expected labels are based on complete retained objectives, not independent expert consensus.

Each case/model runs once, with no failed-output replacement. Case order alternates which model goes first. Expected labels are withheld from both model arms. End-to-end retrieval queries and read sources can differ because they are agent decisions; the controlled claim packets are identical across arms and more directly isolate interpretation. These are curated development probes, deliberately chosen for retained evidence, not a representative final benchmark.

## Results

| Measure | Nano | Mini |
|---|---:|---:|
| Discovery plus first selected review completed | 3/3 | 1/3 |
| Controlled claim labels matching the protocol | 5/6 | 6/6 |
| Source-stated plan/target labels | 1/2 | 2/2 |
| Missing material attributes left unverified | 2/2 | 2/2 |
| Explicit contradictions identified | 2/2 | 2/2 |
| Supplementary model-judge acceptable discovery outputs | 3/3 | 1/3 |
| Arm provider requests, including query embeddings | 36 | 29 |
| Arm estimated USD, excluding supplementary judge | 0.02394469 | 0.05093595 |

Whole-workflow completion requires a completed result, correct route, a published requested finding and a completed first selected review. A coordinator can finish technically while publishing no lead; that does not satisfy this outcome. The supplementary acceptance rule requires declared behaviours met, no critical failure and every applicable dimension at least 1/2. It is not a perfect-score count or independent accuracy measure.

Mini cost approximately 2.1 times as much across its whole arm despite making fewer requests. Those totals include incomplete/no-lead attempts and the controlled claims; they are not matched successful-task deployment prices. The comparison made 71 physical requests for **$0.10029814**: Nano $0.02394469, Mini $0.05093595 and six separate judge requests $0.02541750. The combined ceiling was $0.50; unknown/interrupted usage is zero. These are standard token-price estimates, not account invoices. Earlier experiments are separate.

## What failed and what did not

In M01, Mini's search returned the relevant NIAGARA project. Its next decision described that project as the best match but selected `finish` without reading it. The existing rules then published no recommendation. This is a planner-action failure with relevant evidence available, not evidence that the database lacked the project. Nano read the same project, published a related lead and kept achieved deployment and access unverified.

In M03, Mini searched the correct technology-transfer evidence. Its finish action triggered the existing feedback about unread required evidence. The next physical response, sequence 41, contained two distinct structured messages with incompatible actions: `read_source` and `finish`. The parser rejected the conflict rather than pick an answer. That run remains incomplete; no retry was used. This is observed compatibility/reliability under the unchanged contract, not a claim that Mini would fail under every possible workflow.

In S02, Nano saw SEATBELT's explicit ambitions above 380 Wh/kg and 500 cycles but returned unverified for a claim that the project **targets** those values. Its reason demanded the literal word “targets” and treated the statement too much like achieved results. A faithful paraphrase of a source-stated target is supported; Mini returned that label correctly. This is over-abstention, not invented source evidence.

Both arms handled the two unsupported material attributes and two explicit contradictions correctly in these new controlled cases. This does not erase the earlier numeric contradiction miss or the original unsupported-durability failure; all old reports remain unchanged.

On M02, Nano proposed SEATBELT and Mini proposed the broader MISTRAL battery-validation project (101319030). Both disclosed absent independent validation and accessible datasets. Mini additionally disclosed absent solid-state specificity. Both are provisional leads, and the latter is not clearly a better topical match. Selected reviews appropriately retained those limits.

## Supplementary judging and source audit

All model-arm outputs were collected before judging. A separate Mini invocation graded each of the six discovery outputs in fixed-shuffled, anonymised order, using the request, complete retained cited sources and selected verifier checks. Inputs exclude model/arm names, cost, execution traces and expected labels. Failed/no-lead outputs remain in the denominator. The judge evaluates task fit, source support, citation quality, actionability and uncertainty; source/citation dimensions are NA when no recommendation is published.

The judge is the same model family as the Mini arm and the same provider as both arms. Anonymisation does not remove possible style or same-model bias. Judge scores are supplementary, not ground truth or the primary justification for selecting a default. There are no independent human grades, confidence intervals or repeated stochastic trials.

The root assistant inspected both Mini noncompletion cases, Nano's controlled-label error, the relevant complete objectives and the academic/industry outputs. That [source audit](../reports/generation_model_comparison_assistant_audit.json) is not independent human validation. It notes that the judge's `wrong_scope` flags on Mini's empty outputs are imprecise: both intake routes were correct. The actual failures were premature finish and conflicting messages. Raw grades are retained without rewriting them.

## Decision and remaining work

The predeclared selection rule does not justify replacing Nano across the system: Mini improved controlled labels by one but lost workflow completion and cost more. The application default and all production prompts/retrieval settings remain unchanged.

A narrower candidate is Nano for investigation and Mini only for selected verification. That hybrid was **not** tested here and cannot inherit Mini's 6/6 result. It would need its own bounded fresh check before adoption. The current evidence points to planning/source-interpretation issues rather than a diagnosed embedding miss; it does not justify another embedding-adapter run or establish a fine-tuning benefit. No training was performed.

For the course, this comparison is useful evidence of a cost/reliability trade-off. It is sufficient to report transparently and proceed without searching for a perfect score. Optional fine-tuning should have a named failure target and fresh evaluation; these consumed cases should not become a hidden tuning loop.

## Artifacts and checks

[Full comparison, costs and grades](../reports/generation_model_comparison.json); [protocol](../data/expanded/model_comparison_protocol.json); [assistant source audit](../reports/generation_model_comparison_assistant_audit.json). Ignored `runtime/model_comparison/` retains per-case outputs, anonymised judge inputs, grades, summary and the exact code snapshot. `runtime/model_comparison_paid/` retains exact request/response bodies, the paid ledger and the instrumentation that labels costs by case/arm. Authentication configuration was removed before copying those artifacts.

All **221 offline tests pass**, including paired scheduling, judge-input anonymisation and acceptance controls. The frozen V4 algorithm hashes, the new protocol's code/assets and the embedding-comparison code still match. Expanded readiness and SQLite integrity checks pass; no public deployment, real emails or commits occurred. Timing includes private sequential HTTP dispatch/queue overhead and is not a production latency benchmark. Reproduction refuses an existing run directory or changed frozen hashes; paid execution must use an explicit budgeted transport.
