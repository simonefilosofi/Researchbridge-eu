# Development v3: constraints before generation

## Purpose and scope

The version 2 comparison exposed two invalid choices: the single investigator attempted an industry tool on an academic-only task (D01), and selected verifier outputs labelled future hypotheses supported (D04 and D05). Existing runtime validation stopped them. Version 3 constrains the choices offered to the model before generation while preserving those checks.

This candidate changes the single-agent planner schema and verifier output schema. Models, embeddings, evidence, case requests, prompt text, routing, budgets and human approval requirements remain unchanged. It is a bundled control variant, not a change to retrieval or embedding quality. Original version 1 and version 2 manifests/reports/outputs remain unchanged.

## Scope-specific planner actions

`single_agent.planner_schema` creates a fresh schema after intake:

| Intake route | Permitted action values |
|---|---|
| scientific | search_academic, read_academic, finish |
| industry | search_industry, read_industry, finish |
| both | search_academic, read_academic, search_industry, read_industry, finish |
| clarification | no investigation; return the clarification as before |

The role restriction is carried by the action enum sent through strict structured output. Combined requests still allow both roles; this does not hardcode their order or select source IDs. The shared template is not mutated. The existing runtime scope check remains authoritative if an invalid response is injected or a provider does not follow its schema. Intake could still misunderstand a request, so route correctness still needs evaluation.

## Claim-specific verification statuses

`verify_proposal.verification_schema` creates one check schema per supplied claim ID. Factual and mixed claims retain supported, contradicted and unverified as available labels. Future hypotheses permit only contradicted and unverified. Contradicted still requires explicit incompatible read evidence; lack of evidence is not contradiction.

For multiple claims, the array item uses nested `anyOf` alternatives, each with a single claim-ID enum and its own status enum. A hypothesis cannot evade its status restriction by taking the factual branch, because that branch requires a different ID. Every object has required fields and disallows extra properties. A single-claim packet uses a plain object item. Read source IDs remain constrained, and the array retains the expected number of checks.

OpenAI documents nested `anyOf` within its supported strict schema subset; see the [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs), checked during implementation. No new dependency was added. A new paid request has not yet checked this particular generated schema with the configured snapshot.

The public response remains `checks: [...]`, preserving claim IDs, statuses, reasons, evidence IDs and remaining checks. Duplicate/missing claims, unread citations, unsupported status for hypotheses and missing follow-up checks are still rejected by runtime validation. Invalid responses are not silently relabelled unverified, and no fabricated review is substituted. The bounded correction policy is unchanged.

This enforces the existing distinction between source facts and future work. It does not extract new factual subclaims from each hypothesis or prove that a suggested application is sensible. In particular, blocking supported for a hypothesis does not make its prerequisites correct, and a completed review is not proof of market validation. Outreach remains subject to human review and exact-message approval, with mock submission as before.

## Offline checks and remaining work

All 169 tests pass. New regressions inspect the actual schemas sent through the client path for scientific, industry and combined planning; verify that status permissions are bound to claim IDs; preserve support labels for source facts; and ensure schema-violating hypotheses still fail closed with no outreach authorization. These are constraint/control tests, not fresh model-quality scores.

The active preparation freeze is `data/evaluation/evaluation_freeze_manifest_v3.json`. It records current source hashes and references the original v2 manifest hash, reusing identical evidence/case/model assets. The paid runner remains blocked on a committed clean tree. No paid calls, held-out execution or changes to the previous evaluation artifacts were made for this implementation.

After committing this candidate, first check provider acceptance and behaviour on predeclared development cases in a new output directory. Preserve failures and account for all spending. A full same-case comparison and independent source-based grades are needed before claiming improved completion or usefulness. Stronger-model experiments and data expansion remain separate variants.


## Subsequent execution status

This candidate was committed and evaluated. The preparation sections above are retained as the pre-execution record. See [development-comparison-v3.md](development-comparison-v3.md) for actual completion/cost results and [supplementary-grading-v3.md](supplementary-grading-v3.md) for both model judging passes and remaining adjudication issues. No independent human scores have been assigned.
