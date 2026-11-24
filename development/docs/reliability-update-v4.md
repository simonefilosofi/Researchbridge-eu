# Version 4 reliability update and assistant adjudication

## Scope

This candidate implements the four requested follow-ups to version 3: query-length alignment, investigation of the verifier's incomplete response, explicit evidence-gap explanations, and a source-based assistant adjudication of disputed model grades. These are development changes, not a fresh paid evaluation or proof of improved accuracy. Existing v1–v3 outputs, provider ledgers, model grades and blank human-review templates are unchanged.

## Query limits

The single-agent, scientific-specialist and industry-specialist planner schemas now set query `maxLength` to 350, matching the existing academic/industry tool input boundary. Non-search actions can still leave the query empty; search tools continue to require nonempty text. Queries are not silently truncated, tool limits are not enlarged, and the existing runtime guards remain effective if an injected/provider response violates the schema.

This addresses the observed D05/D10 A0 failure path, where the model generated overlength follow-up queries. Offline tests check outgoing schema limits, acceptance at the exact industry boundary, rejection above it and preservation of scoped actions. Only a new live development run can establish whether generated behaviour improves.

## Verifier failure diagnosis and response change

The saved D01 A2 provider response is incomplete with `max_output_tokens`. It contains one incomplete assistant message, starting with a finish action but continuing an unused query string with extensive escaped whitespace until the 500-token planner cap. It is not a completed JSON object and cannot safely be recovered as a finished decision. The original failure remains in v3 results.

The verifier planner now returns a root object containing one `decision`, constrained to a nested alternative:

- Finish: only `action` and a concise `reason`.
- Search: `action`, query (1–250 characters), scope, sector and concise reason.

Finish has no query or other unused search fields. Reasons are limited to 160 characters, and planner strings exclude tabs and line breaks in both schema and runtime validation. Nested alternatives keep an object root and required fields, using the strict schema mechanisms already used for per-claim status controls. The planner prompt describes the short response shape.

The 500-output-token allowance, one optional search, correction policy and overall budgets are unchanged. Incomplete/refused/provider-invalid output is still rejected without extracting a seemingly useful fragment or automatic retry. A retained regression fixture reproduces the original unfinished whitespace response, which still fails closed with one provider attempt and no review/outreach approval. New tests verify minimal finish shape, bounded search fields, canonical source handling and the same token allowance. This is a targeted design response to the observed path; it is not a guarantee that a small model will never produce incomplete output in another field. Live provider compatibility and behaviour remain to be checked after commit.

## Readable evidence-gap explanations

A small deterministic helper provides role-specific explanations and a next step. Single-agent and coordinator outputs now carry `coverage_explanations`; standalone insufficient-evidence industry outputs do too. The normalised evaluation export preserves the new field.

For industry, it says no supported application can be published from the evidence read, identifies the retained heat-pump/forest-inventory pilot, and explicitly distinguishes an evidence gap from absence of real market need or commercial applications. It recommends checking appropriate sources and stakeholder workflows/purchasing criteria. Academic gaps similarly distinguish missing retained evidence from absence of suitable European researchers and recommend checking methods, access and interest.

The wording does not claim that every gap is caused by corpus absence: relevant notes may exist but not have been read. Failed investigations remain failed, with errors/unresolved roles rather than fabricated evidence-gap success. Combined requests can retain a successful role and disclose the other role's gap.

Old v3 packets are not regenerated with these explanations. A model judge's original input remains exactly what it saw, and changed exports must use a fresh directory. The interface remains a later phase; the backend now supplies the explanation it needs.

## Separate assistant adjudication

[assistant_adjudication_v3.json](../reports/assistant_adjudication_v3.json) records a retrospective, unblinded assistant source review of all twenty original v3 investigation outputs. It binds each review to the saved record hash and retained source bundle, applies the original six dimensions with explicit NA reasons, and leaves both model judging passes untouched. This is not independent human grading, not a calibrated model judge, and not the primary benchmark. No overall accuracy rate is claimed.

The adjudication distinguishes these issues:

| Issue | Assistant finding |
|---|---|
| D07/D08 clarification | Appropriate gathering of essential research details; no shortlist is required yet. Evidence/citation dimensions are NA, and task fit should not be zero solely for asking relevant questions. |
| D09/D10 completed gap outputs | Correctly avoid forcing unrelated evidence, but a bare industry-gap flag does not fully explain corpus limits or separate missing evidence from market absence. This is an explanation defect, not justification to invent citations. |
| D05/D10 A0 errors | Internally generated overlength queries; not essential information missing from the user. Intermediate source reads do not count as a published answer. |
| D02 A0 software/model use | Relevant complementary research, but contribution and experiment wording presuppose delivery/use of planned software. Check availability, access and scale compatibility before running it. Clarification is NA rather than zero. |
| D03 both arms | Methodological claims follow from the full objective, but attached sentences omit the exact self-supervised/zero-shot and cross-domain statements. Citation identity is not complete claim-level coverage. A new proposed experiment need not already exist in source documents. |
| D05 A1 industry proposal | Useful interview direction, but fewer training labels, field calibration and independent field-validation measurements must remain distinct. The retained sources establish neither the labeling bottleneck nor a business saving. |
| D01/D06 scientific suggestions | Retain the distinction between planned capabilities, who actually performs the work, current availability and external access. Participant metadata supports geography; objective text alone is not the only supplied evidence. |

The numerical assistant labels are diagnostic, not replacements for model scores. Source qualification and current activity/access remain unverified. A real teammate can still review the original anonymised packets without reading any of these judgments. No selected-verification content grades have been invented.

## Checks, versioning and next step

All **175 offline tests pass**. Source/evidence checks pass for `evaluation_freeze_manifest_v4.json`. The original v3 freeze remains unchanged; v4 references its hash and reuses identical evidence/model/case assets. Query and verifier constraints are tested through the relevant call paths, explicit gap text survives normalisation, and the original incomplete provider response stays rejected.

Historical exact replay intentionally stops matching changed planner schemas; only the unchanged clarification case still replays exactly. Old replay reports remain historical records. No similar-request replay or live fallback was introduced to make them pass.

No API calls or real outreach were made for this update, no new dependency was added, and the six held-out cases remain untouched. The runner requires committed code before a fresh paid development-only compatibility/regression check. Use a new output directory for the candidate; never resume v3 with v4 code. A focused check of the affected development cases must be labelled a regression check, not a full or independent benchmark. Do not freeze the final backend or consume held-out cases solely because these offline controls pass.


## Subsequent user-authorized live check without commit

The user explicitly asked to continue without committing. A working-tree snapshot with file hashes and tracked diff was archived before execution, without changing the normal CLI gate or claiming a committed revision. The targeted D01/D05/D10 live regression completed 6/6 investigations and 2/2 applicable selected reviews for $0.01525310. See [regression-v4.md](regression-v4.md). The original preparation and offline sections above are retained as historical context; full comparative evaluation and independent semantic quality assessment remain pending.
