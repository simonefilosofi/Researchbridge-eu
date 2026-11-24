# Development comparison runner

The same-tools single-agent baseline (A0), frozen L4 adapter (A1), paired selected review (A2), sequential paid-request ledger and anonymised review exports are implemented. No paid inference or development/held-out evaluation run has occurred in this milestone. **150 tests pass**, including 22 new baseline/runner tests using synthetic provider replies.

## What changed

`scripts/single_agent.py` uses the same intake function, AcademicTools, IndustryKnowledge, source-sentence attachment and industry evidence validators as the coordinator. It has one planning loop over the union of four search/read actions, then one combined scientific/industry output with at most one correction. It never calls a specialist agent or verifier. Intake and final formatting count against its budget. Tool scope follows the user request; unsupported industry topics can return an honest evidence gap. Source-backed output fields do not prove the model's rationale is correct; that is the human evaluation's job.

`scripts/evaluation_runner.py` preserves the existing coordinator implementation. A sequential evaluation-only adapter substitutes frozen tool constructors, not model replies or findings. Both arms search the same 250-project semantic pilot and 13-note industry corpus, and can read original objectives after discovery. A0 gets the same overall 10-model/12-tool/6-embedding/90-second discovery limits, with no delegations; A1 retains its existing specialist-local caps and up to two delegations. This is the actual production architecture, not a retuned stronger L4 baseline.

A2 reviews the predeclared role/index in the exact saved A1 output and records its parent hash. It never reruns discovery or edits the original recommendation. Its extra budget/cost is reported separately. Verification's targeted academic search is restricted to BM25 over the same frozen pilot, rather than widening to all catalogue search results; canonical original objectives and retained industry notes remain accessible. This controlled scope is recorded in the execution manifest before inference.

The pilot enforces its original date, 2026-11-16. The preparation manifest also records 2026-11-17 as the preparation/effective date. The runner explicitly uses the pilot date for both arms rather than passing an incompatible later date. This operational clarification is declared before paid results; no prompts, witness references or scoring criteria changed.

The original prepared protocol retains its as-of-preparation readiness labels. Implementation readiness is now recorded here and in the preflight report; it does not silently rewrite the frozen protocol/case hashes. The executable snapshot is recorded in a separate manifest when paid execution starts.

## Commands

From the repository root:

```sh
# Read-only data/model/code checks; no generation, embedding or source refresh request.
python3 scripts/evaluation_runner.py

# Existing evidence-preparation fingerprints still match.
python3 scripts/prepare_evaluation.py --check
```

Preflight currently reports `commit_required_before_paid_run`. The agreed [protocol](../data/evaluation/evaluation_protocol.json) explicitly requires a committed execution revision/freeze. The preparation and implementation changes are uncommitted, and the agent has not created a commit. After committing the reviewed files, rerun preflight; it should report `ready`. This gate is part of the saved evaluation protocol, not a request to approve an unspecified change.

After that, the concrete development command is:

```sh
python3 scripts/evaluation_runner.py --run --max-cost-usd 0.50
```

For a separately labelled small smoke subset, choose a new output directory:

```sh
python3 scripts/evaluation_runner.py --run --case D07 \
  --output runtime/evaluation_smoke_clarification --max-cost-usd 0.10
```

The runner executes development only; it exposes no held-out execution switch and rejects H-series IDs. The full run shuffles 20 A0/A1 discovery tasks with the frozen seed, adding applicable A2 reviews immediately after their A1 parents. A selected subset is explicitly stored in its own execution manifest; do not present a smoke run as all ten cases.

The common five contact/drafting workflow specifications remain a separate shared-backend evaluation stage. Their deterministic controls are covered by existing tests; this runner does not yet perform the two planned paid draft samples. There is no real email/form submission.

## Cost, failures and resume

`scripts/evaluation_transport.py` records a durable request attempt before the provider call, associates it with case/arm and reserves an uncached-input/output estimate against the explicit ceiling. It prices only the pinned nano and small-embedding models. Unsupported models/endpoints stop rather than receive an invented zero price. All bounded application correction calls count.

Current standard list rates were checked on 17 November 2026: nano $0.20/M input, $0.02/M cached input and $1.25/M output; small embeddings $0.02/M input. These are estimates, not invoices or account-specific guarantees. The current [nano documentation](https://developers.openai.com/api/docs/models/gpt-5.4-nano) marks the snapshot deprecated. A read-only authenticated model-catalogue lookup confirmed account visibility, but no Responses availability test was made. If the configured model fails, preserve the failure and explicitly version any model change instead of silently substituting another model. [Embedding pricing](https://developers.openai.com/api/docs/models/text-embedding-3-small).

The ledger reserves UTF-8 input bytes plus a generous framing allowance and maximum requested output tokens, without assuming a cache discount. Actual reported usage replaces that reservation. A failed request, missing usage or interrupted attempt remains unknown and stops further paid calls until reconciled; it is never counted as free. Reaching the reservation ceiling stops the batch and retains completed and blocked records. This is a conservative application-side standard-token-price guard, not a provider billing limit.

Completed case JSON is reused on resume without asking the model again, including incomplete/poor outputs. A started marker without a final result blocks automatic rerun, even when provider responses happened before interruption. An A2 parent hash must still match A1. A changed execution fingerprint requires a new directory, preserving earlier failures/settings. A process lock prevents concurrent execution within one output directory; this harness is sequential and its constructor adapters are not for a threaded product server.

The final check verifies frozen evidence/models and all executable script hashes again. Do not edit code or refresh evidence during a run. Source drift invalidates interpretation; existing output traces are retained for audit. Physical provider timing is recorded separately from backend elapsed time. If sandbox transport later uses captured-response replay, label that as replay rather than calling it uninterrupted live latency.

## Output and grading

The ignored output directory contains:

- `execution_manifest.json`: committed revision, full script hashes, source/protocol fingerprints, dates, models, ordering and spending ceiling.
- `Dxx-A0.json`, `Dxx-A1.json`, `Dxx-A2.json`: raw traces/results plus normalised user-facing output; paired A2 includes its parent hash.
- `provider_ledger/`: request hashes, attempts, usage, cost estimates, timing and failure state, without credentials.
- `review_packets.json`: shuffled, pseudonymous user-facing output for a reviewer.
- `review_key.json`: arm/case mapping; keep it separate from the blinded reviewer.
- `grading_template.json`: blank six-dimension scores, required-behaviour checks and source-review notes.
- `summary.json`: mechanical routing/budget checks and cost ledger, with quality explicitly pending.

Perfect blinding is not guaranteed: verification text or error patterns can reveal architecture. Keep audit traces separate and disclose that limitation. The runner does not automatically mark recommendations useful or factually supported. The 0–2 rubric and primary acceptable-case rule remain those in the [evaluation protocol](evaluation-protocol.md). Citation ID validity is not semantic support. Teammate grading/adjudication and useful/factuality comparisons are still required.

See [implementation/preflight evidence](../reports/evaluation_runner_checks.json). Next: commit the concrete snapshot, rerun preflight, run development within the stated ceiling, inspect results and obtain human grading. Final cases remain reserved.
