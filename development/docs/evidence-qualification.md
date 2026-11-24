# Requested attributes and mixed-claim verification

Completed 18 November 2026. This is a bounded prototype update: make requested/source attributes explicit, require material-part review, and evaluate the specific failure mechanism. It does not aim at perfect verification or replace the previous 7/8 supplementary result.

## Implementation

The optional expanded profile adds `attribute_checks` to each academic recommendation: a central requested attribute, its `source_status` (`source_stated`, `not_established`, or `contradicted`), source sentence IDs and a concise note. There are one to three checks per lead. Generation instructions explicitly cover attributes in both the user's research and desired contribution. A requested adjective cannot become a project capability merely by appearing in the profile.

Source-stated means the retained source states the work or plan, not that a capability is available or a result was delivered. Contradicted requires explicit incompatible evidence. A related lead is still allowed when a requested attribute is missing, but the missing requirement is appended to the displayed unknowns. For example: “related liquid-metal electronics project; soil compostability not established.” The attachment validates source IDs against the selected project's original sentences. It does not mechanically prove semantic entailment.

Verification now decomposes each selected claim into one to three `material_parts`, each with text, status, evidence IDs and a reason. The existing claim-level status remains visible. A deterministic check downgrades an overall supported label if any part is unresolved, and downgrades contradicted if no part has an explicit contradicted label. It preserves the original aggregate label in `model_status_before_control` if changed, and supplies a remaining check when needed. It never upgrades a claim into supported. The existing source-read, per-claim status and human-approval controls remain active.

The controls are in `scripts/evidence_qualification.py`, installed by `expanded_runtime.activate('expanded')`. Scientific generation and the same-tools baseline receive the same attribute contract; the selected verifier receives the material-part contract. Scoped restoration preserves baseline V4. No new model, encoder fine-tuning, automatic outreach or interface changes were added. Restart the Python server to load the new backend modules.

## Fresh focused evaluation

The [protocol](../data/expanded/evidence_qualification_protocol.json) was frozen before the first paid request, with source/code hashes, expected controlled-claim labels, model versions and the judge prompt. All outputs and failures are retained. One attempt per probe, no replacement outputs. Generation remains Nano; the supplementary judge is a separate Mini model from the same provider.

Two fresh end-to-end requests concern liquid-metal soft electronics. D01 asks for repairability/recyclability and separates source plans from outcomes; D02 asks for soil compostability and explicitly requires disclosure if the objective does not establish it. Both completed discovery and selected verification. D02 retains the related project while clearly identifying the missing compostability attribute. These requests deliberately exercise the new contract; they are not blind naturalistic tasks.

Six deliberately constructed claims use two real complete retained CORDIS objectives: Liquid3D (101045072) and ReMade@ARI (101058414). Labels are manual protocol judgments, not independent expert consensus. Expected labels are withheld from both the verifier and judge. These probes test verification directly rather than pretending the system naturally generated the erroneous claims.

| Claim type | Expected-status matches |
|---|---:|
| Explicitly source-stated plans/offers | 2/2 |
| Supported statement plus an unsupported material attribute | 2/2 |
| Explicit numeric contradictions | 1/2 |
| Total controlled claims | 5/6 |

The two missing-attribute cases correctly remain unverified: recyclable electronics do not establish demonstrated six-month soil compostability; an infrastructure-access offer does not establish guaranteed immediate free access for every external laboratory. No live aggregate label required deterministic downgrading: the model produced consistent overall/part labels in this sample. The downgrade mechanism is exercised by deterministic tests.

The remaining error is C05. Liquid3D's objective expects recovery **over 80 percent** of microchips/circuit metals; the test claim says **less than 20 percent**. The verifier quoted the correct evidence but called the claim unverified rather than contradicted. The part was also mislabelled, so the aggregation control cannot correct it. We retain that error rather than add a special numerical rule for this case.

## Supplementary review and limits

The Mini judge received the task/claim, complete retained sources and verifier output in eight separate contexts, after all investigations/reviews were collected. It confirmed the missing-compostability distinction and flagged the numeric contradiction miss. Its boolean verifier-appropriateness assessment was true for seven of eight outputs; that is not a general accuracy or acceptance score.

The judge itself is fallible. For C03 it returned an independent claim label of supported while its reason explicitly said the combined claim could not be supported and endorsed the verifier's unverified label. It also populated the independent-claim-status field for discovery probes despite instructions to mark that field not applicable. These raw values are retained and not silently repaired or used as discovery-quality scores. The assistant's [source audit](../reports/evidence_qualification_assistant_audit.json) records the inconsistencies and is not independent human grading.

There is also excessive caution: generation sometimes marks European location unestablished because the final objective-only context lacks participant metadata, although the catalogue filter already requires European academic participation. That is a context/presentation limitation, not proof of missing European coverage. Attribute checks can still omit or misinterpret an important qualifier, and model-based material decomposition can still make errors.

This is a narrow development check with shared sources, not a representative held-out benchmark or a paired old/new comparison. Do not compare 5/6 controlled claim labels numerically with the earlier 7/8 whole-output supplementary acceptance result. Original V4 and prior expanded results remain unchanged.

## Checks, cost and artifacts

All **218 offline tests pass**, including six new qualification checks for missing attributes, cross-project citation rejection, mixed-claim aggregation, silence versus contradiction, explicit statuses, source scope and profile restoration. The original 36 V4 algorithm hashes and frozen embedding-comparison code still match; expanded readiness and SQLite integrity checks pass.

This focused run made **38 physical requests**, estimated **$0.06198999** under a $0.25 ceiling: Nano $0.01984375, Mini $0.04214550, query embeddings $0.00000074. Unknown/interrupted usage is zero. Cost estimates use retained standard token rates, not account billing guarantees. Earlier evaluation/expansion costs are separate. Timing includes sequential transport dispatch overhead and is not a production latency benchmark.

Tracked reports: [evaluation and all grades](../reports/evidence_qualification_evaluation.json) and [assistant source audit](../reports/evidence_qualification_assistant_audit.json). Ignored `runtime/qualification/` contains per-case outputs, judge inputs/grades and the exact evaluated code snapshot; `runtime/qualification_paid/` contains request/response evidence and the paid ledger. Authentication configuration was removed before copying. The evaluator refuses existing output directories and mismatched frozen hashes; paid reproduction requires a budgeted transport. No real emails or commits were made.

The requested three steps are complete. This is a reasonable checkpoint for comparing a separately defined model/adaptation variant, while retaining the documented semantic and judge limitations. No additional data expansion or fine-tuning was performed during this update.

## Subsequent model comparison

A separately frozen Nano/Mini comparison is complete: Nano 3/3 workflows and 5/6 controlled labels; Mini 1/3 workflows and 6/6 controlled labels. The previous focused scores above are unchanged. See [fresh paired comparison and the decision to retain Nano](generation-model-comparison.md). No model training or production switch occurred.
