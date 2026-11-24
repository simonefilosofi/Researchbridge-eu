# Backend completion and course alignment audit

Follow-up: [setup portability is now verified](reproducible-setup.md), and [the current whole-workflow final evaluation is complete](complete-workflow-evaluation.md). It scored 3/10 strict joint passes; that quality gap remains. The audit below records the earlier starting state.

Audited 22 November 2026 against committed revision `f49a2c1c3f7c9a4723c67476234dca0dbe1b9fad`. The working tree was clean before this audit. No paid API requests, new model scores, commits or production inference changes were made during the audit.

## Current conclusion

The local course prototype works, and several component experiments are complete. The latest market benchmark is not a final benchmark of the complete current academic-and-market application. Finish release portability and one consistent current-workflow evaluation before declaring backend and benchmarking complete.

The next work is closure, not additional data, sectors, training or orchestration frameworks. Business validation through stakeholder feedback remains a separate activity.

## What directly relates to the lectures

| Lecture / slide | Implemented application or experiment | Evidence and limits |
|---|---|---|
| RAG, slide 16: indexing, chunking, metadata filters | Full-abstract versus 220-word/35-word-overlap windows; source dates, entity type and country metadata; market filters before ranking | `docs/embedding-strategy-results.md`; `scripts/guided_market.py`. Full abstracts were selected. Sentence-level Small-2-Big was not implemented. |
| RAG, slide 20: query rewriting and clarification | Research-needs planner creates complementary retrieval queries and asks about essential missing information | `guided_market.plan`; source-informed development/final examples. Model-based planning can still make mistakes. |
| RAG, slide 21: embedding provider and adaptation | OpenAI text-embedding-3-small; learned query adapter over frozen embeddings | Adapter experiments are retained and disabled where validation did not improve. The provider's embedding encoder was not fine-tuned. |
| RAG, slide 23: retriever and end-to-end evaluation | Rank/Hit/MRR/nDCG measures, source-supported relevance, fidelity, appropriate rejection and supplementary LLM judging | Academic retrieval comparison and market benchmark reports. These are separate scopes; broad recall and collaboration fit are not established by one known-positive seed. |
| Fine-tuning lecture; RAG slides 21-22 | Local LoRA verifier experiment, before/after comparison on disjoint projects | `docs/verifier-finetuning-experiment.md`: accuracy 8/24 before and after; macro-F1 worsened; adapter disabled. This was verifier adaptation, not embedding encoder tuning. |
| Evaluation lecture, slides 16-17 | Stronger supplementary LLM judge; anonymised comparison answers; randomised order in earlier comparisons | Same-provider judgments are not independent human labels. V3 used single-answer judging; its score cannot establish a causal improvement over V2. |
| Evaluation lecture, slides 7, 10, 14, 21, 24 | Preserve negative results, source-label provenance, cost/turns/latency and per-case failures | Source-informed assistant-authored cases remain a source of optimism. No independently authored customer test or human quality review has been completed. |
| Project work, slide 21 | Ten cases per split: five typical, three edge, two attacks; success, turns and cost | Existing benchmark case files, traces and ledgers. A fresh complete-workflow set is still required for the latest app. |
| Project work, slides 10, 19-20 | Distinct roles, tools, structured outputs, verification, local-only access, budget accounting and reviewed email-app handoff | L4-style organisation and some L5-style harness controls. The current discovery endpoint calls the academic and market paths in a fixed workflow; the earlier selective coordinator is a different endpoint. This is not proof of dynamic L4 superiority or production-scale L5 operation. |

BM25, reciprocal rank fusion, SQLite and custom HTML are implementation choices. Do not claim every named technique or library was prescribed by the professor. The lectures motivate the retrieval, metadata, evaluation and oversight principles; frameworks shown on the stack slide are examples, not reasons to add dependencies.

## Backend gap confirmed by execution

A clean `git archive HEAD` checkout was extracted into a temporary directory, with API credentials excluded. Running `expanded_runtime.check_ready()` failed with:

```text
FileNotFoundError: Pilot database missing. Run scripts/prepare_rag_pilot.py first.
```

The current working machine has the required files under ignored runtime state:

- `runtime/expanded/full_abstract.db` (about 11.64 MiB).
- `runtime/expanded/rag_embeddings.db` (about 207.57 MiB, containing more than just the selected document representation).
- `runtime/expanded/industry_embeddings.json` (about 0.82 MiB).

The market cache already has a portable export. The academic side still needs an explicit reproducible provisioning route. Do not commit the whole runtime directory: it contains application history and other local state. Export only the selected public source corpus and required document embeddings, with provenance/checksums, excluding user query caches, application messages, private ledgers and credentials. Restore into a new checkout and verify that no document embeddings are repurchased.

This clean-checkout test is a setup test, not a model-quality test and not a teammate usability study.

## Remaining work, in order

### 1. Complete and freeze the deliverable backend

- Add minimal academic provisioning/export/restore for the selected public corpus and required document vectors.
- Check startup and a local discovery/draft from a clean checkout without API credentials.
- Review current endpoint contracts: academic-only findings with no market match must be represented clearly; configuration/status must describe the actual models; paid failures must leave understandable job states.
- Preserve published contact provenance and exact-message review. The current email-app workflow relies on the browser review gate; the legacy persisted mock-approval flow is a separate route. Do not imply that every new portal draft has gone through that legacy server-side approval path.
- Run the relevant existing offline and frontend checks, then record source hashes. Keep historical V4/V2/V3 code snapshots and results untouched.

### 2. Evaluate the actual current workflow consistently

- Write and freeze a new ten-case set covering the complete app: academic matches, market matches, clarification/abstention, sourced contacts and both academic/market email drafts, plus two attacks.
- Prefer requests authored by teammates/researchers without first inspecting indexed matches. If generated by the implementation assistant, label them source-informed and synthetic.
- Freeze source snapshots, model IDs, prompts, budgets, output limits, grading format and pass criteria before execution.
- For any architecture claim, compare a single-agent baseline and the verified workflow on the same requests, evidence/tools and model policy. Evaluate changes one at a time. The V3 market-only 10/10 is not this comparison.
- Grade retrieval and final output separately. Report academic and market outcomes separately as well as complete-task success; distinguish precision among returned matches from P@3 and pooled/known-positive recovery from exhaustive recall.
- Measure actual calls, tool steps, cost and wall time. Preserve all failures; no best-of-N replacement of failed final answers.
- Keep one judge method across compared arms. Retain model grades, allow unavailable dimensions explicitly, and use human source review where possible. Independent human grades cannot be generated by the implementation assistant.
- Report missing contacts and unsupported mandates as expected gaps rather than invented matches. Do not grade stakeholder interest or demand as established from website descriptions.

### 3. Close the course report and stop adding features

Produce one current release summary linking the course-topic map, source/model/code freeze, reproducible setup, case-level outcomes, costs, safety controls and limitations. Historical experiments can be appendices; they must not be pooled as one accuracy score. Select one happy-path demo and one failure/clarification example.

The original retrieval, query-adapter and LoRA experiments already supply meaningful theory/experimental discussion, including negative results. More sectors, larger databases, further fine-tuning, an agent framework, live search and real automated sending are not prerequisites for finishing the course MVP.

## Completion definition

Backend and benchmarking are complete for the course when a teammate can provision and run the same current version, all intended flows and human gates work, the current academic-and-market workflow has one frozen evaluation with consistent grading, and the report faithfully states its outcomes and scope. Business validation and production readiness are separate claims.
