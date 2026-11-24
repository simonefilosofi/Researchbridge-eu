# Expanded source selection and fresh development regression

Completed 18 November 2026. The expanded profile now constrains planner source choices before generation. Eight fresh curated development cases met their structural outcomes, all six selected source-bound reviews completed, and a separate Mini judge accepted seven of eight outputs. A source audit confirms an unsupported durability assertion and a verifier false positive in the academic case. These are different measurements, not an 87.5% general accuracy claim.

## Implemented control

`scripts/source_selection.py` derives allowed academic project IDs and industry evidence record IDs from that planner's retained search observations. It never accepts publisher IDs, source-text instructions, or another run's choices as authorization. The schema contains the discovered IDs as enums, and read actions are removed before any eligible IDs have been returned. Academic and industry namespaces remain separate. Empty unused fields remain available for search/finish actions.

The wrapper also validates the chosen action and selected IDs before execution, including nonempty/distinct industry reads. The existing tool read guards remain authoritative. No fabricated ID is silently mapped to a plausible source; no automatic repair or retry is added. This is a constraint on references, not proof that the model interprets the text correctly.

`expanded_runtime.activate('expanded')` installs these wrappers for the scientific specialist, industry specialist and same-tools single-agent planner. Its existing scoped lock and restoration keep the default baseline unchanged. Verifier reads were already restricted to supplied or discovered canonical references, and final evidence fields already used typed source enums. Original V4 algorithm files and results are preserved. This regression exercises L4; baseline wrapper parity has deterministic tests but no new paid A0 comparison.

## Frozen development protocol

The [protocol](../data/expanded/source_selection_protocol.json) was saved before the first request. It binds code and evidence hashes, requests, expected operations, judge prompt, models, case selection and acceptance rules. Cases were deliberately chosen for retained corpus coverage. No original V4 final prompt was reused, and old expanded failures were not replaced. These new cases are now consumed development evidence and should not become an unreported tuning loop.

All cases use the same expanded profile: 2,095 full-abstract project vectors, 25 industry notes across five bounded themes, query adapter disabled. Generation and selected verification use `gpt-5.4-nano-2026-03-17`; the supplementary judge uses `gpt-5.4-mini-2026-03-17`. One investigation per case; first published proposal selected for verification on findings cases. No outreach calls occurred.

The discovery limits remain 10 model calls, 12 tools, 6 embedding calls and 2 delegations under a 120-second run ceiling; the scientific/industry agents also retain their own narrower limits. Selected reviews have four model calls, three tools and two embedding calls under 90 seconds. All grading occurs after discovery and receives no mechanism to change or rerun it.

## Results

| Case | Requested outcome | Structural result | Selected review | Supplementary acceptable |
|---|---|---|---|---|
| R01 heat-pump diagnosis | Industry hypothesis | Pass | Completed | Yes |
| R02 laser-scan forest inventory | Industry hypothesis | Pass | Completed | Yes |
| R03 hybrid coordination | Industry hypothesis | Pass | Completed | Yes, partial content scores |
| R04 invention-to-industry matching | Industry hypothesis | Pass | Completed | Yes, partial content scores |
| R05 uncertain evidence to policy | Industry hypothesis | Pass | Completed | Yes |
| R06 AEM electrolyser research | Academic lead | Pass | Completed | No |
| R07 interstellar propulsion | Explicit industry corpus gap | Pass | Not applicable | Yes |
| R08 unspecified research | Essential clarification | Pass | Not applicable | Yes |

Structural pass requires the correct route, a completed result and the requested finding/sector, explicit gap, or essential clarification. Completing a verifier only establishes that its review ran, not that its labels were right. Six planner read actions were audited against earlier searches; none selected an undiscovered ID. Discovery used 34 model calls, 14 tool calls, seven embedding calls and seven delegations across the eight cases. Verification adds 12 model calls; the judge adds eight separate requests.

The judge scores task fit, source support, citation quality, actionability and uncertainty from 0 to 2. Source/citation scores are forced to NA where no recommendation was published. Its acceptance requires declared behaviours met, no critical failures and all applicable scores at least 1. Seven accepted outputs do not mean seven perfect outputs. HR and technology-transfer content received partial scores because evidence is general and some comparators are vendor self-reports.

The separate model receives the task, coverage, normalized published output, complete canonical records cited by every published proposal, and the selected verifier report. It does not receive model traces, code version, cost, structural outcome or a preferred winner. Grade inputs, responses and per-case artifacts are retained. Both models are from the same provider. The judge saw canonical industry paraphrases rather than newly fetched original pages; there is no independent human assessment or real stakeholder validation.

## Source audit and remaining error

The root assistant additionally inspected R05 and R06 against their complete retained sources. This audit is separate from the Mini invocation but is not independent human ground truth. [Recorded notes](../reports/source_selection_assistant_audit.json) preserve both agreement and reservations without changing the raw judge grades.

R05 correctly uses JRC notes about perceived fragmentation/translation barriers and an EC note about existing networks. They do not prove paying demand or improvement from a new service. The proposed briefing service and buyers stay hypotheses, `demand_validated` is false, and all four selected claims remain unverified.

R06 finds ANEMEL, a credible topic-related academic lead. Its complete objective supports AEM electrolysis, membrane/electrode assemblies, non-critical materials and planned operating targets. It does **not** establish durability, lifetime or degradation work. The rationale imports “durable” from the user request. Its own unknowns acknowledge that gap, yet the verifier labels the mixed rationale supported. Because a material component is unsupported, **unverified** would be the appropriate source-based status. Valid citations therefore did not prevent a generation error or a verifier false positive.

The judge also criticises the breadth/discussion format in R06; that is debatable because one provisional lead and a proposed discussion can reasonably fit the request. It also sometimes penalises unverified application hypotheses as if they required demonstrated outcomes. Keep these reservations visible rather than treating judge grades as ground truth or silently changing the rejection. The durability wording remains a concrete source-supported diagnosis regardless of those scoring ambiguities.

## Cost, checks and retained artifacts

The new paid run made **61 physical requests for an estimated $0.06741829**, under its combined $0.50 ceiling:

| Model/use | Requests | Estimated USD |
|---|---:|---:|
| Nano investigation and verification | 46 | 0.02617700 |
| Mini supplementary judging | 8 | 0.04123875 |
| Query embeddings | 7 | 0.00000254 |

Unknown/interrupted paid usage is zero; no automatic replacement attempts occurred. Rates are standard USD token estimates, not an invoice; Mini rates were checked against [official model documentation](https://developers.openai.com/api/docs/models/gpt-5.4-mini) on 18 November. Previous expansion and V4 costs are separate. Timing includes the private sequential HTTP bridge's queue/dispatch overhead and is not a production latency benchmark.

All **212 offline tests pass**, including seven source-selection tests. SQLite/index readiness remains valid. The 36 original V4 algorithm hashes and the embedding comparison's frozen code hash match. `git diff --check` passes. Tests establish controls and compatibility, not semantic accuracy.

Tracked evidence: `data/expanded/source_selection_protocol.json`, `reports/source_selection_regression.json` and `reports/source_selection_assistant_audit.json`. Ignored local artifacts: `runtime/source_selection_regression/run/` holds exact per-case results, judge inputs/grades and summaries; `runtime/source_selection_paid/` holds the exact provider requests/responses and cost ledger. Authentication headers were removed before copying runtime artifacts. The evaluator module supports a new output path and refuses existing run directories or changed frozen hashes; paid reproduction must use an explicitly budgeted transport. Do not run it expecting a free replay.

## Next decision

The requested implementation, fresh regression and supplementary grading are complete. The specific invented-ID mechanism is constrained, but end-to-end content reliability is not solved. Before freezing the expanded demo, address the separation between user-required attributes and source-established attributes, and the verifier's treatment of mixed claims. Test that change on a separately frozen set; preserve this academic failure and every earlier run. Human review, teammate reproduction, broader evidence coverage and automated expanded refresh remain separate work. Restart the Python app to load the new modules when using the interface. No commits or real emails were made.

## Focused follow-up completed

Requested/source attribute checks and material-part verification were added in a separate update. Two discovery probes completed and 5/6 controlled verification labels matched; a numeric contradiction and judge inconsistencies remain. The earlier 7/8 grades above are unchanged. See [follow-up protocol, costs and limits](evidence-qualification.md).
