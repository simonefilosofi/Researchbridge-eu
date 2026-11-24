# Targeted live regression for the uncommitted v4 candidate

## Authorization and provenance

The user explicitly requested continuing without committing. The normal paid CLI commit gate was left unchanged. This run used a separately recorded, user-authorized working-tree snapshot instead of claiming a clean committed execution revision.

The base commit is `50ef7a0b7e9428419d1b85a0d2e6b77e875cda47`, but the actual evaluated code is the uncommitted v4 candidate. The manifest records that distinction, current source hashes and all pending paths. `runtime/evaluation_regression_v4/working_tree_snapshot/` contains the exact Python source/test files, regression fixture, evaluation specifications/manifests, per-file hashes and tracked-change patch. Credentials and private application data are excluded. Large frozen datasets remain referenced by their original paths and hashes. Executable hashes were checked during request resumption; no agent code was edited during execution.

This is a targeted check of reused development failures, **not a full development comparison, final benchmark or unbiased accuracy estimate**. No held-out case was executed.

## Cases selected before execution

- D01: academic investigation and selected scientific verification, covering the previous incomplete verifier planner response.
- D05: forest-industry investigation and selected industry verification, covering the single-agent overlength-query failure.
- D10: unsupported pigment/manuscript industry topic, covering the other overlength-query failure and explicit corpus-gap explanations.

Each request ran once with A0 and A1. The predeclared selected-review policy ran on the saved A1 outputs: two applicable A2 attempts and one not-applicable record. Failure outputs were not rerun for replacement successes. Models, evidence, case requests and per-run limits remained those of the v4 preparation freeze.

## Actual results

| Check | Result |
|---|---:|
| Investigations completed with the expected structural outcome | 6/6 |
| Applicable selected reviews completed | 2/2 |
| Not-applicable selected review | 1 |
| Physical provider requests | 34 |
| Estimated total token cost | $0.01525310 |
| Spending ceiling | $0.15 |
| Unknown usage / replacement reruns / held-out runs | 0 / 0 / 0 |

D01 returns the academic lead for both architectures, and its selected scientific review completes with the compact decision shape. D05 returns a source-backed industry hypothesis for both architectures. D10 returns no fabricated market application and includes the deterministic explanation of the two-sector pilot, the distinction between missing evidence and absence of a real market, and a next investigation step.

All observed search queries were within the existing 350-character tool limit (lengths 79, 124, 141, 146, 189, 217 and 309). The actual provider accepted both the bounded investigator schemas and the verifier finish/search alternatives. No selected hypothesis was certified supported. The verifier's planner token allowance remained 500; no limit increase or partial-response salvage was used.

These results establish compatibility and the observed recovery paths for three selected requests. They do not establish independent recommendation quality, a general superiority claim, a final success rate or that incomplete provider output can never recur. New live generation differs stochastically; the bundled changes do not isolate causal effects of each edit.

## Transport, review and remaining work

The environment used the same exact-request curl capture method as earlier comparisons. Committed application functions are not being claimed: these were the exact snapshotted uncommitted functions. Per-case original payloads/responses, usage, conservative reservations and physical request durations are retained. The instrumented budget clock excludes tool-orchestration waiting; do not treat it as uninterrupted service latency.

The machine-readable [regression_v4.json](../reports/regression_v4.json) contains case outcomes, query lengths, budgets, cost, source gate and snapshot references. Original outputs, ledger, harness, source bundle, citation checks and blank review packets are under `runtime/evaluation_regression_v4/`. No new semantic quality grades were assigned, and the earlier supplementary/assistant grades remain attached to the original v3 answers. All prior result and grade records remain unchanged. Temporary auth configuration was deleted and is not included.

The 175-test offline suite had passed for the same unchanged executable sources before this run. A full v4 development comparison and any independent human grading remain separate work. Keep the held-out cases reserved until selecting the final configuration. No commit, real message, booking or outreach action was performed.
