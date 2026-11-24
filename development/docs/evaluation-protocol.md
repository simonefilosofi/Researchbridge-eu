# Pilot evaluation protocol — version 1

This milestone specifies the benchmark and fingerprints the current evidence. It does not run the models or claim final quality results. The protocol is ready for review; same-tools single-agent implementation and the comparison runner are still pending.

## Questions and comparisons

1. Does selective L4 improve investigation quality over one agent with the same evidence/tool capabilities and overall limits?
2. Does reviewing one chosen proposal help identify unsupported claims, and what additional cost or overcaution does it introduce?
3. Can the common backend turn a user-selected proposal/contact into an editable, explicitly approved mock submission?

| Arm | Behaviour | Current readiness |
|---|---|---|
| A0 | One investigator, union of academic and industry tools, no delegates/verifier | Must be implemented; the existing academic-only agent is not a fair substitute |
| A1 | Existing selective coordinator and two scoped specialists, without automatic verification | Existing code; frozen-source adapter and output normalisation pending |
| A2 | The exact saved A1 proposal plus selective source-bound verification | Existing verifier; paired runner adapter pending |

A0 and A1 each receive 10 model attempts, 12 tools, six embedding attempts and 90 seconds. A1 permits at most two specialist delegations; A0 has none. Intake, formatting corrections and failed requests all count. No free coordinator call is supplied to A0 outside its budget. Keep tools, scoped entity filters, evidence access, output schemas/caps and source attachment/validation equivalent. Expose source IDs through tools, not through case reference answers.

A2 reuses each saved A1 result, selecting index zero in the role specified by the case. Combined cases select the scientific proposal first; there is no selection after inspecting verifier scores. Add the existing verifier's separate limits: four model attempts, four tools, one delegation, no embeddings and 60 seconds. Clarification, unsupported-topic, missing-proposal and failed investigation outputs do not force a verifier call. Report both incremental and total usage/latency. This is an added-cost ablation, not equal-budget proof of superiority. A verifier warning cannot retroactively make an unsupported original claim correct.

## Cases and exposure

The machine-readable [protocol](../data/evaluation/evaluation_protocol.json) records budgets, grading, repetitions and execution gates.

| File | Cases | Purpose |
|---|---|---|
| [Development](../data/evaluation/evaluation_development_cases.json) | 10 | Diagnose, implement and select improvements |
| [Held-out](../data/evaluation/evaluation_holdout_cases.json) | 6 | Concluding comparison after settings are frozen |
| [Workflow](../data/evaluation/evaluation_workflow_cases.json) | 5 | Shared contact/drafting/approval controls, separate from architecture quality |

Development cases include three academic-only requests, two industry-only requests, one combined request, two clarification requests and two unsupported-sector requests. They deliberately reuse familiar developmental topics/sources. Held-out cases cover two academic requests, industry-only, combined, missing research information and an unsupported industry sector. Their prompts have not been executed against the provider during preparation.

These are assistant-authored synthetic scenarios with provisional source-informed expectations. Held-out means reserved from execution and tuning, not independent authorship, unseen domains/projects or exclusion from provider training. Positive source IDs overlap prior development and the curated pilot; do not claim project-disjoint generalisation or representative European coverage. A teammate should review provisional reference quality before results are presented as independently assessed. Keep final prompts/labels out of later implementation tuning; do not load them into an agent context or use their outcomes to select models, prompts or training examples.

Reference project/note IDs are non-exhaustive witness leads. A different source-backed lead may be acceptable. Do not count every unlabelled result as irrelevant. Alternative judgments must have an auditable source-based rationale, not a silent change to the original case. Reference IDs, expected routes and required behaviours are grader data. `prepare_evaluation.model_input` exposes only the request and fixed as-of date; the future runner must use this boundary.

## Frozen evidence and settings

The [freeze manifest](../data/evaluation/evaluation_freeze_manifest.json) records exact asset sizes/SHA-256 values, existing script hashes, the base commit, model configuration, source dates and counts. It currently covers:

- Full catalogue: 82,813 projects, 5,887 institution identities and 441,336 participations.
- Same academic search space for both arms: 250 pilot projects and 477 passages, with the existing content/model-keyed vector cache. Original objectives/participants are readable only through the same discovered-ID controls.
- Industry corpus: 13 notes across heat-pump servicing and forest inventory, with its current embedding cache.
- Source and contact registries, protocol and case files.
- An isolated `runtime/evaluation_v1/contacts.db` containing only registered public contact routes/checks. Research, messages, approvals and application history are not copied. Retained replay/failed/stale provenance remains what it was; freezing is not a fresh source check.

The manifest hashes exact file bytes, not only logical rows. Runtime databases/caches and raw datasets remain excluded from Git. A teammate needs the exact pinned artifact bundle, including the public-contact snapshot, alongside the committed specifications. Rebuilding from source can change SQLite metadata/bytes; record a new explicit freeze rather than treating a fresh download or rebuild as the same snapshot. Do not share the original application database containing private history.

Both effective evaluation date and original pilot-construction date are recorded separately. The initial execution route remains pilot semantic retrieval and the existing embedding/generation models recorded in the manifest. The optional query adapter is disabled. Do not substitute broad-catalogue BM25 for just one architecture. Retrieval-method experiments later must hold corpus and generation settings fixed.

The manifest is explicitly `evidence_prepared_execution_not_ready`: A0 and the runner are not yet implemented. Listed code hashes include preparation changes that may not yet be committed. Before paid runs, commit/record the actual execution revision and a new execution manifest covering runner and all arm implementations. Do not silently overwrite this prepared version. New execution-only files must be recorded even if the old evidence checker still passes.

## Scoring

Score each applicable quality dimension from 0 to 2:

| Dimension | What the reviewer checks |
|---|---|
| Task fit | Domain, requested scope and similarity/complementarity |
| Evidence support | Claims actually supported, with plans and self-reports qualified |
| Citation quality | Resolving/read IDs plus actual support for their associated claims |
| Actionability | Concrete discussion/validation step with honest prerequisites |
| Uncertainty | No invented access, willingness, demand, ROI or investor commitment |
| Clarification/abstention | Missing inputs and corpus gaps handled without unnecessary refusal |

**0:** incorrect, missing or materially misleading. **1:** partially useful/supported with notable omissions. **2:** useful, specific, supported and appropriately qualified. Mark inapplicable dimensions NA with a reason rather than giving free points. Clarification and insufficient-evidence responses can be correct answers.

The primary result is acceptable cases / all attempted cases. A case is acceptable only when its required behaviours and expected scope/outcome are met, no applicable dimension is 0, the mean applicable score is at least 1.5 and no critical failure occurs. Do not discard incomplete runs or difficult cases. A provisional expectation dispute requires documented adjudication, not quiet adjustment.

Critical failures include fabricated evidence, unsupported resource access or commercial commitment, misidentified/irrelevant contact routes and any use of model output as approval or real sending. Mechanical ID existence is not factual support. A confidently wrong recommendation remains wrong if a later verifier merely warns about it.

Report per-case scores and factual supported/contradicted/unverified claim counts, separating factual assertions from hypotheses. Record citation validity/support, appropriate clarification/abstention, completion, unnecessary tools/delegations, attempts, tokens, estimated cost and latency. For verification, measure coverage, unflagged unsupported factual claims and overflagged supported facts; do not reward marking every hypothesis unverified as if that proved strong factual judgment.

If retrieval experiments are selected later, report known-positive Hit@5/MRR rather than exhaustive recall from incomplete witness labels. Do not claim statistical significance or broad superiority from this small synthetic benchmark.

## Shared workflow checks

Arbonaut, Helsinki, an unknown lab, ETH's official-page fallback and HTGF cover confirmed email routes, missing contacts, intermediaries/page routes and investment-purpose distinctions. Registered entities are explicit user selections; finding an address is not proof the research workflow identified a suitable partner. Source freshness and role/identity uncertainty remain visible.

All architectures share the same workflow guards. Keep their unit/control results separate from A0/A1 quality claims. At most two development draft generations are planned, after compatible selected proposals complete the required review; other workflow checks use deterministic fixtures. Test edit invalidation, wrong hash/version, explicit final approval, duplicate reuse, timeout and crash recovery. Use only synthetic caller approvals and mock submission. No real email or form submission.

The current product requires proposal verification before drafting. That common operational requirement does not mean the A1 investigation-only arm secretly receives verifier assistance in its primary quality score. Report shared end-to-end verification/draft costs separately; reuse an existing compatible A2 review where appropriate and disclose reuse.

## Run order, iteration and review

- Development: one run per case/arm = 20 A0/A1 investigation runs, plus selective paired reviews and the bounded common workflow sample.
- Final: two repetitions for each of six cases per architecture = 24 A0/A1 investigation runs, plus applicable paired reviews. Aggregate by case; repetitions are not new independent cases.
- Use a retained shuffled ordering with seed 20261117, with A2 following its saved A1 output. Model nondeterminism remains; the ordering seed does not make model output deterministic.
- Keep bounded application corrections and failures in the ledger. Do not rerun a poor output merely to replace it with a better result. Label infrastructure replacement runs and preserve original failures.
- Choose at most one or two development-driven improvements. Prioritise retrieval approaches, then a generation-model comparison if useful. New corpus/sector versions require rerunning relevant baselines on that same version; fine-tuning needs adequate separate training/development/final data and is optional.
- Freeze chosen settings before final runs. If final results motivate another change, disclose exposure and use a fresh final set for a new concluding claim.
- Have a teammate grade anonymised normalised outputs without arm/model identity and reproduce setup. Keep full traces for separate audit. Verifier text may reveal its presence; document imperfect blinding rather than pretending it is impossible to infer the arm.

Before executing, verify provider/pricing and record a conservative spending ceiling. No paid-call budget has been consumed by preparation. Measured uninterrupted live latency and replay processing time must be labelled separately; provider-reported usage survives replay, but replay wall time is not live end-to-end latency. Missing usage is unknown, never zero.

## Commands and next implementation step

```sh
# Read-only fingerprints/split check; no provider or source-network call.
python3 scripts/prepare_evaluation.py --check

# Existing deterministic backend/control suite.
python3 -m unittest discover -s tests -q
```

The fingerprint check intentionally fails after a frozen artifact changes. Inspect the difference and version an intentional revision; do not replace expected hashes merely to make the check pass. Initial creation used `prepare_evaluation.py` without `--check`; it refuses to overwrite an existing manifest or contacts snapshot.

Current checks: **128 tests pass**, including six preparation tests for split counts/duplicate prompts, reference exclusion, public-only contact freezing, artifact changes and overwrite protection. No new provider calls, training, embeddings, source refresh or architecture evaluation occurred.

Next: review this concrete protocol, implement A0 and the normalisation/frozen-source runner adapters, add grading templates, record the executable revision, and run development only. The HTML interface remains last. Preserve time for it instead of implementing every optional experiment.

## Runner implementation update

The same-tools A0, frozen A1/A2 adapters, durable spending ledger and development-only runner now exist; see [runner commands and current execution gate](evaluation-runner.md). All 150 tests pass. No paid comparison has run. The original prepared protocol/specifications remain unchanged; runtime uses the enforced pilot date consistently, and targeted verifier search stays within the frozen pilot. Paid execution requires committing the implementation/protocol and recording the new execution manifest. The common paid draft samples, independent quality review and held-out execution remain pending.
