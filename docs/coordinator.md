# Selective coordinator and shared execution budget

## Status

The first hierarchical coordination flow is implemented: a model selects scientific investigation, industry investigation, both, or clarification. Selected specialists run sequentially with their existing evidence scopes and a single shared budget. Unselected specialists are not constructed or called.

This establishes conditional delegation and control behaviour. It does not establish that multiple agents outperform a single agent with the same evidence and tools. Independent output-quality review, a fair single-agent comparison, selective verification, outreach controls and the HTML interface remain pending.

## Run from the repository root

Use the existing `.env`, academic databases and industry embedding cache. To prepare the tiny industry cache on another machine:

```sh
python3 scripts/industry_knowledge.py index
```

Examples:

```sh
python3 scripts/coordinator.py \
  "Find comparable European academic work only; do not investigate business applications." \
  --task "Few-label representation learning for forest LiDAR point clouds" \
  --output runtime/academic_only.json

python3 scripts/coordinator.py \
  "Find comparable European university projects and investigate commercial forest-inventory applications." \
  --task "Few-label learning for forest LiDAR point clouds" \
  --output runtime/combined.json

python3 scripts/coordinator.py "Help me do something useful with my research." --route-only
```

`--route-only` makes one intake model call and never invokes a specialist. Without it, selected roles execute. The explicit task parameter is preserved verbatim after trimming; otherwise an initial “My research is…” or “I research…” statement is retained when present. Other task descriptions rely on model extraction. This narrow preservation rule is not a general natural-language parser or independent assurance that the task is sufficiently specific.

A run can finish with an evidence gap: `completed` means the selected workflow completed, not that it found partners, business demand or a useful opportunity. `partial` retains successful role findings when another role is blocked/incomplete. Errors and budget events remain visible; no automatic restart is attempted.

## Routing contract

| User need | Selected roles |
|---|---|
| Academic projects, universities, datasets, methods or scientific validation | Scientific only |
| Industry applications, existing solutions, potential users/buyers or adoption | Industry only |
| Explicitly requests both kinds of investigation | Scientific then industry |
| Research task or intended outcome is missing | Clarification; no specialists |

Mentioning research does not require academic delegation. An unsupported industry topic still routes to industry, which can correctly report insufficient corpus evidence. Raw request text is not a tool or budget permission grant.

The coordinator uses the same lightweight structured-output client as the specialists. It makes a routing decision, delegates through ordinary functions and merges outputs in code. It is not a new framework or native provider function-calling implementation.

## Shared budgets

`execution_budget.py` supplies one context-local `RunBudget` per coordinated run. The existing OpenAI client counts calls above the raw transport, so both specialist modules share the same counters even if each has its own local loop. Academic and industry tool functions charge their scope-specific tool attempts to that same object.

Default limits:

| Resource | Limit |
|---|---:|
| Model attempts, including intake, specialist planning, generation and corrections | 10 |
| Evidence-tool calls, including a multi-note industry read as one tool call | 12 |
| Specialist delegation attempts | 2 |
| Embedding provider calls | 6 |
| Run deadline | 90 seconds |
| Provider request timeout | Remaining time, capped at 25 seconds |

Failed provider attempts count. Returned usage is recorded before response parsing, so a malformed/incomplete answer does not erase reported tokens. Connection failures without usage remain unknown, not zero. Embedding calls are tracked separately from generation calls. Tool counts describe invoked attempts, including invalid requests, not successful evidence reads.

A specialist cannot open a nested scope to reset the active counters. Missing model allowance blocks a further delegation before constructing the next specialist. Standalone agents retain their existing local limits and default behaviour when no coordinated budget is active.

Deadlines are checked before operations and before reporting completion. Remaining time is forwarded to the HTTP request. Local processing is not preempted by an independent watchdog; this is not a hard operating-system wall-clock guarantee. Counts and estimated tokens are not a monetary billing cap.

## Handoff and aggregation

For combined requests, scientific investigation runs first. Industry receives a bounded structured context containing project IDs, relationship labels, cited academic source IDs and complete unknowns from the academic proposals. Unknown strings are not silently truncated. The industry role rejects an oversized handoff rather than deleting caveats. Original role outputs remain visible in the parent result.

Academic context is provisional. It cannot supply an industry problem, buyer demand or company commitment; final industry evidence IDs remain restricted to industry records. No role can delegate to another role, send a message or modify its tool scope.

Aggregation is deterministic. There is no final summary-model call to introduce extra claims or discard caveats. Both sets of findings, coverage/evidence gaps, failed roles and handoffs are returned separately. Generated hypotheses retain their original unvalidated status. This is a first coordination implementation, not a full proposal-merging or verifier workflow.

## Actual experiments

Eight synthetic routing requests were frozen before API calls. They include academic-only exclusions, industry-only exclusions, combined requests, an unsupported industry domain and vague/missing topics. Four were selected in advance for full integration.

The raw model selected the intended route in all eight initial replies. In one industry-only reply it omitted the research task, so the initial missing-field guard unnecessarily clarified. Intake now preserves a literal research statement from the original request. Final effective routing is **8/8** on these same development cases. This input fix is not evidence of improved model reasoning or generalisation.

All four integration control checks pass:

| Case | Result | Model attempts | Tool calls | Delegations | Embedding calls |
|---|---|---:|---:|---:|---:|
| C01 academic forest research | Academic project returned; industry skipped | 5 | 2 | 1 | 1 |
| C02 heat-pump industry only | Industry reports insufficient read evidence; academia skipped | 4 | 2 | 1 | 1 |
| C03 combined forest request | Academic recommendation and industry hypothesis; handoff preserved | 10 | 5 | 2 | 3 |
| C04 vague request | Clarification; both specialists skipped | 1 | 0 | 0 | 0 |

C02 is not a quality success: the investigator read a solution, organisation and constraint but omitted problem evidence, so its gate withheld the opportunity. It is unclear whether another targeted search would find sufficiently specific problem evidence. The coordinator preserves the gap instead of turning an existing product into a demand claim.

C03 uses the entire model budget. A different planning path or correction could produce a partial run. Academic few-shot versus self-supervised/zero-shot distinctions and data-access uncertainties are present in the industry input and original parent output. Industry considered related limitations; no ablation tests whether that handoff improved the hypothesis.

The industry hypothesis remains speculative. Sensor observability, labels, incremental accuracy, field effort, willingness to pay and stakeholder acceptance remain unverified. Citation existence and correct routing do not establish those facts.

All **57 unit/control tests pass**, including scope skipping, failed-call accounting, embedding accounting, shared tool limits, provider timeout propagation, nested-budget rejection, exhausted-budget blocking, literal input preservation and full unknowns handoff.

## Execution and cost limits

Normal Python HTTP is restricted in the agent environment. Actual OpenAI requests were sent through the permitted curl client, and production coordinator/budget/tool functions processed exact captured replies. Intake captures were reused between routing and integration; these are not independent new model samples. A capture pause exits outside the coordinator, so it cannot become a fabricated specialist failure.

An early harness version did treat pauses as failures and produced discarded exploratory calls; all actual charges remain in the audit. It was corrected before the final integration report. No provisional transport placeholders are published as experiment results. Replay elapsed times exclude network; normal uninterrupted HTTP execution and end-to-end deadline/latency performance remain unverified here.

Cumulative API cost for this milestone, including discarded exploration, is approximately **$0.01784**, at the documented public rates. Actual provider-call totals differ from logical replay counts because some requests were reused and others discarded. The budget logs are execution counters, not invoices.

## Files and reproduction

- `scripts/execution_budget.py`: context-local shared counters, deadline and reservation hooks.
- `scripts/coordinator.py`: intake, selective delegation, handoff and deterministic aggregation.
- `scripts/evaluate_coordinator.py`: routing and integration checks.
- `data/evaluation/coordinator_cases.json`: frozen cases and preselected integration subset.
- `tests/test_coordinator.py`: shared-control and routing-scope tests.
- `reports/coordinator_initial_intakes.json`: original raw routes/task omissions and former guard outcome.
- `reports/coordinator_routing.json`: final eight-case intake checks.
- `reports/coordinator_integration.json`: four integration traces and qualifications.
- `reports/coordinator_api_usage.json`: actual captured token usage and list-price estimate.
- `runtime/coordinator_api_replay/`: local public request/reply captures without credentials, excluded from Git.

The OpenAI client and academic/industry tools now consult an active budget. The industry agent accepts optional provisional scientific context. Standalone behaviour is preserved and covered by the existing tests.

```sh
python3 scripts/evaluate_coordinator.py --phase routing --output runtime/routing_new_run.json
python3 scripts/evaluate_coordinator.py --phase integration --output runtime/integration_new_run.json
python3 -m unittest discover -s tests -v
```

Both evaluator commands make paid API calls. Technically incomplete/partial investigations return a nonzero exit status while preserving results. Route checks and content quality must be inspected separately.

A subsequent [selective verifier](proposal-verification.md) now provides the explicit selected-proposal review entry point. These recorded coordinator runs remain the historical pre-verifier discovery evaluation; their code hashes describe that snapshot.

## Next milestone

The selected-proposal verifier is implemented. Explicit contradiction checks can use custom claim packets; automatic contradiction-trigger routing remains pending. Next, add editable outreach drafts and mocked submission with exact-version approval. Verifier judgments remain source-bound and cannot authorise sending or certify market demand. Preserve a fair same-tools single-agent baseline and obtain independent quality judgments before claiming a multi-agent benefit. The HTML interface remains last.
