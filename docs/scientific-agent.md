# Scientific collaboration investigator

## Status

A single bounded tool-using academic agent is implemented. It chooses whether to search, read a discovered project, refine a query, or finish. It then proposes a scientific connection using only original records it actually read. This is the next backend milestone, not L4 coordination or a finished recommendation service. No interface has been added.

Source access, citation provenance and budgets have deterministic checks. Live development runs reached the expected projects. An initial user-role confusion was addressed by attaching the user's stated task and source capability statements in Python; generated prose is limited to the relationship and proposed joint work. The explicit-profile path is ready for teammate review. Free-text clarification remains unreliable, and independent quality evaluation is still required before L4 claims.

## Run locally

Use the existing local `.env` and databases. The same inexpensive generation model and unchanged document embeddings are used. The trained query adapter remains disabled.

Explicit profile input avoids asking the model to re-extract already reviewed fields:

```sh
python3 scripts/scientific_agent.py "Find comparable European research" \
  --task "Interpretable MRI segmentation of paediatric brain tumours" \
  --need "Comparable scientific work at European universities" \
  --mode pilot_semantic --output runtime/scientific_example.json
```

The profile fields are supplied explicitly by the caller; the backend does not certify that a human reviewed them. The future interface will provide a review step. Additional methods, resources and availability are not inferred as known facts.

A free-text request uses the existing clarification function first:

```sh
python3 scripts/scientific_agent.py "I work on medical AI and want a European university collaborator."
```

For broad catalogue retrieval instead of the small semantic pilot:

```sh
python3 scripts/scientific_agent.py "Find a complementary validation lead" \
  --task "CNS tumour imaging model" \
  --need "Independent multimodal cohorts and multicentre validation; access and independence require checking" \
  --mode catalogue_bm25 --as-of 2026-11-16
```

Modes are explicitly labelled:

- `pilot_semantic`: cached embeddings over the existing curated 250-project/477-passage corpus, using its frozen date. This does not search the full catalogue semantically.
- `catalogue_bm25`: lexical search across the retained catalogue, filtered by scheduled ongoing status and European higher-education participation. It does not require an embedding request, but the agent still makes generation calls.

Both modes read original project objectives from the main SQLite catalogue. Passing a different as-of date to the frozen semantic pilot is rejected.

## Agent behaviour and boundaries

The model selects a JSON action; ordinary Python functions enforce dispatch. This reuses the existing standard-library OpenAI adapter rather than installing Pydantic AI at this stage, a deliberate simplification of the provisional stack. It is a model-directed tool loop, not a fixed search/read sequence, and not native provider function-calling. It has no sub-agent delegation.

1. Accept an explicit scientific task/need, or extract and clarify a free-text request.
2. `search_knowledge(query)` returns bounded academic project leads. The role cannot request industry entities, web fetching or messaging.
3. `read_source(project_id)` accepts only a project found by that run. It checks scheduled status and a non-ended HES participation, then loads the full stored objective and European academic participation records. European scope comes from the provenance and filtering of the retained catalogue; unknown capabilities remain unverified.
4. The model can refine its query or finish. Repeated identical searches stop the run. A repeated read of an already retained original finalises from that evidence without another tool call. Search excerpts are not enough to support a final proposal: only read objectives can be cited.
5. Generate at most two proposals with a relationship, rationale, proposed partner contribution, joint next step and unknowns. Python attaches the user's stated research and exact source-stated capability sentences; the model does not author those factual fields. The output schema restricts project and sentence IDs to the read context. Python attaches exact source quotations, URLs, dates and participants. One bounded output correction is allowed.

Contributions and joint work are proposals for discussion, not commitments. Project objectives describe stated plans. Consortium membership does not establish partner-specific dataset ownership. Rationale and capability support require semantic review even when citations are valid.

Default limits are eight model attempts including clarification/correction, four evidence-tool calls, and a 90-second run deadline. Requests receive the remaining timeout capped at 25 seconds. Deadline checks happen between operations; local SQLite work is not preempted. Failed API attempts and source/validation errors retain partial trace and publish no final findings. Tokens/cost are not a hard billing cap. Unknown API usage on a failed request is retained as unknown, not zero.

No web tools, email, delegation, background work, industry sources or user-interface implementation are included. These are standalone bounds. A subsequent [coordinator](coordinator.md) now adds a shared budget across intake and both constructive specialists.

## Actual development checks

The existing three synthetic cases were reused, plus a separate explicit-input version of T01. This is integration debugging, not a new independent benchmark.

| Request | Outcome |
|---|---|
| T01 free text: comparable paediatric tumour segmentation | Unnecessary clarification; expected lead withheld |
| T01 with explicit task and need | Expected project returned; similarity label; two tool calls |
| T02 semantic: complementary CNS validation lead | Expected project returned; complementarity label; three tool calls |
| T02 broad BM25 | Expected project returned; complementarity label; two tool calls |
| T06 vague medical AI | Clarification with zero evidence-tool calls |

The semantic T02 trace searched, read EUcanAI, searched again and finished. The extra search has no demonstrated quality benefit. Broad BM25 has different candidate coverage, so these runs cannot establish retriever superiority.

Review of the first proposal version found substantive problems despite the expected IDs (retained in `reports/scientific_agent_before_profile_fix.json`):

- T02 proposals misinterpret “investigative lead” as the user volunteering to lead cohort harmonisation. The user actually seeks a potential partner for their imaging model.
- One candidate-capability description overstates evidence for independent cohorts. Independence and external access should be unknowns, not established capabilities.
- Some T01 user/partner contributions are conflated or weakly useful.
- Free-text clarification is still stochastic and can withhold an otherwise useful lead.

The output contract was then revised: user contribution comes from the explicit profile, candidate capability is extractive source text, and generated joint-work proposals use separate user-research/partner-need fields. The final repeated source-selection runs retained the expected IDs and labels without the original user-leadership interpretation. Proposed resource access still requires verification; independent semantic scoring remains pending.

Implementation checks also caught and fixed an overly strict unused-argument check and a schema alias bug. Dynamic project/sentence enums must have independent schema objects; a regression assertion now verifies that they do. Original rejected outputs remain in local API reply captures and their charges remain in the audit.

Actual API charges for this implementation experiment are estimated at **$0.014544**, including rejected outputs and schema-debugging calls. This excludes prior experiments. See the usage report for rates and actual token counts.

The restricted agent environment could not use normal Python HTTP. Real requests were made with the permitted curl client, then the production loop was resumed with exact captured replies and real local tools. Replay processing times exclude network; no end-to-end latency result is claimed. The ordinary Python transport still needs its local smoke check.

## Files and checks

- `scripts/scientific_agent.py`: academic tools, action loop, proposal schema and CLI.
- `scripts/evaluate_scientific_agent.py`: development-case runner.
- `tests/test_scientific_agent.py`: source permissions, clarification stop, budgets, explicit profiles and schema separation.
- `reports/scientific_agent_development.json`: final actual decisions, quotes, tool traces and review findings.
- `reports/scientific_agent_initial_smoke.json`: partial initial completed/rejected runs, with transport placeholders excluded.
- `reports/scientific_agent_api_usage.json`: actual captured-call usage and estimated cost.
- `runtime/scientific_agent_api_replay/`: public payload/reply captures, locally retained and ignored by Git; no auth configuration.

The existing OpenAI adapter, clarification function and semantic retriever now accept optional per-request timeouts. Their default behaviour and existing baselines are preserved.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/evaluate_scientific_agent.py --output runtime/scientific_agent_new_run.json
```

The evaluator makes paid API calls and returns a nonzero exit code for incomplete technical execution. Inspect the saved task/relationship checks too: a completed clarification can still be the wrong behaviour for a specific request. A passing technical run is not a passing quality benchmark.

A subsequent [five-case acceptance check](scientific-acceptance.md) adds two regression fixes: an output constraint for unambiguous leading user intent and full read objectives in planning, with safe finalisation on repeated reads. All automated checks pass after those fixes; assistant review retains three qualifications and independent review remains pending.

## Next gate

Use the explicit profile path to review a real research request. Score relationship support and proposed next steps on new teammate-reviewed requests, keeping resource access and cohort independence unverified until evidenced. These are the unresolved core gates. Only then add the industry investigator and selective coordinator; preserve this single-agent implementation for comparison.
