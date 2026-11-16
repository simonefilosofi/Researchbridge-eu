# Semantic RAG pilot

A subsequent [query-adapter training experiment](embedding-adaptation.md) is complete. It leaves the application unchanged; it is distinct from full embedding-model fine-tuning.

## Revised workflow

The original experiment below is retained as a baseline. A subsequent simplification uses the same cheap model, with two smaller jobs:

1. Extract the user's scientific task and wanted contribution before retrieval. Missing essentials stop the flow with clarification questions; specific requests proceed without demanding access guarantees.
2. Select project and source sentence IDs and briefly explain the connection. Python attaches the exact source text, URL and update date. The model no longer writes quotations. Access, ownership, independence and willingness remain verification questions.

Run the revised workflow:

```sh
python3 scripts/research_workflow.py "I study interpretable paediatric brain tumour segmentation and seek comparable research." --method semantic
python3 scripts/research_workflow.py "I work on medical AI and want a European university collaborator." --method bm25
python3 scripts/evaluate_research_workflow.py
```

The previous `rag_pilot.py answer` and `evaluate_rag_pilot.py` commands preserve the original baseline; use `research_workflow.py` for the revised approach. Both are deterministic RAG pipelines, not yet L4 agents.

**Measured result:** with the previous frozen retrieval contexts, all four specific case/method runs selected their expected project and valid source IDs on the first attempt. The one vague case correctly requested clarification and was shared across the two displayed method rows. There were three assessment calls and four selection calls, costing approximately **$0.004429** in additional estimated API charges. No new embeddings or retrieval tuning were involved.

This fixes the observed clarification/citation behaviour on reused development cases. It does not establish generalisation. Similarity versus complementarity labels remain inconsistent, secondary leads can be indirect, and wording still sometimes blurs planned and achieved work. Full claim-support review is pending. The difficult paraphrase retrieval failure is unchanged.

See [revised evaluation](../reports/research_workflow_evaluation.json) and [additional usage](../reports/research_workflow_api_usage.json). Actual calls used curl followed by production processing of those exact replies; ordinary Python network transport and the revised extracted-query retrieval path were not live-tested here. The controlled comparison deliberately reused prior contexts to isolate the workflow change. Unit tests cover the pre-retrieval stop and evidence attachment.

## Original baseline: status and decision

A working research prototype now performs passage retrieval and structured, source-cited generation. It uses OpenAI `text-embedding-3-small` and the inexpensive `gpt-5.4-nano-2026-03-17` snapshot. The actual API accepted both models. The provider currently marks nano deprecated; keep the model configurable and check availability before a demonstration. This experiment does not establish that nano is suitable for final recommendations.

The result is mixed: embeddings help one vocabulary-gap query, but another misses its expected lead. Generation remains unreliable on clarification and factual support. Keep this pilot as a diagnostic foundation; improve these behaviours before adding specialist agents or scaling the semantic index.

This is a deterministic RAG pipeline. Autonomous tool selection and L4 specialist routing are subsequent work.

## What is implemented

1. Select 250 eligible projects from the existing broad SQLite catalogue: development targets, known distractors, lexical neighbours and seeded background records. This is a curated development corpus, not representative European discovery coverage.
2. Split original objectives into 477 overlapping passages of at most 220 words with 35-word overlap. Preserve exact text, offsets, source URL, update date and documented participants. Stable passage IDs and a corpus fingerprint make comparisons reproducible.
3. Embed the title and passage, cache by model and content hash in SQLite, and use cosine similarity. All 477 vectors are already built locally, with 1,536 dimensions. Reindexing unchanged content generated zero new embeddings in the cache check.
4. Compare semantic retrieval with BM25 over the same passages, with the same five-project limit and one passage per project. BM25 remains useful and costs no embedding call.
5. Generate structured JSON containing a provisional relationship, exact quotes, source passage IDs, explicit unknowns, rejected candidates and clarification questions. Both methods receive the same prompt and source fields. Only the first four academic participants are passed to generation; these are explicitly labelled as a partial membership list.
6. Check project/passage membership and literal quote presence. Permit one visible correction attempt, then fail closed if those checks still fail. There are no automatic network retries. Valid quotes do not prove that the surrounding claim follows from them.

The runtime database and embedding cache are ignored by Git. Manifests, evaluation cases, scripts and reports can be committed. No external vector database, PyTorch, agent framework or SDK is required for this step.

## Setup and commands

Run from the repository root using Python 3. Existing local snapshots and the full catalogue are prerequisites; see [data setup](../data/README.md).

The local `.env` is already configured. On another machine, copy `.env.example` to `.env` and set `OPENAI_API_KEY` locally. Never commit the key. Environment variables take precedence over `.env`.

```sh
python3 scripts/prepare_rag_pilot.py
python3 scripts/rag_pilot.py check
python3 scripts/rag_pilot.py index
python3 scripts/rag_pilot.py search "interpretable pediatric brain tumor segmentation" --method semantic
python3 scripts/rag_pilot.py answer "I study interpretable pediatric brain tumour segmentation and seek comparable European research." --method semantic
python3 scripts/rag_pilot.py answer "I study interpretable pediatric brain tumour segmentation and seek comparable European research." --method bm25
python3 scripts/evaluate_rag_pilot.py
python3 scripts/evaluate_rag_pilot.py --cases data/evaluation/semantic_paraphrases.json --retrieval-only --output reports/rag_paraphrase_evaluation.json
python3 scripts/evaluate_rag_pilot.py --offline --output runtime/rag_offline_preflight.json
python3 -m unittest discover -s tests -v
```

`check`, indexing missing passages, semantic queries and answer generation make paid API requests. The evaluator returns a nonzero exit code on generation/transport failure while retaining its report. Copy reports elsewhere before rerunning if you want to preserve the recorded experiment.

## Actual experiments

The pilot corpus was frozen before running the two additional paraphrase probes. No corpus changes or retrieval tuning were applied for those probes. Labels are provisional, synthetic development judgments, not independent expert labels or a held-out benchmark.

| Case | BM25 expected lead rank | Semantic expected lead rank |
|---|---:|---:|
| T01: interpretable paediatric tumour segmentation | 1 | 1 |
| T02: complementary CNS cohorts and validation | 1 | 1 |
| P01: childhood malignancy delineation paraphrase | Outside top 5 | 1 |
| P02: independent brain cancer collections paraphrase | Outside top 5 | Outside top 5 |

The freight distractor from the earlier full-project BM25 experiment did not appear in the pilot top five for T02 under either method. These are different indexing units and corpus sizes; do not attribute that change solely to embeddings.

The first generation prompt often produced nonliteral quotes. Its initial results and results after one correction are retained separately. One revised prompt was then tested on the unchanged corpus with the same inexpensive model. Final results:

| Case | BM25 generation | Semantic generation |
|---|---|---|
| T01 | Recommendations, references pass | Clarification after correction; useful lead withheld |
| T02 | Clarification after correction; useful lead withheld | Clarification after correction; useful lead withheld |
| T06, intentionally vague | Recommendations; clarification requirement failed | Still invalid quotes after one correction; answer rejected |

Five of six final outputs pass reference checks; this is not five successful task completions. For example, the T01 BM25 summary asserts MRI specificity for a project whose supplied objective does not explicitly establish it, even though its quotes are literal. This is a concrete unsupported claim that a verifier or human review must catch. Full support/usefulness scoring remains pending. Do not present this model as ready for reliable partner recommendations.

All captured provider calls, including original prompts, corrections, revised prompts and smoke checks, total approximately **$0.030978** at the documented public rates, before tax or account-specific pricing. Document indexing used 105,090 tokens, approximately $0.002102. See [usage audit](../reports/rag_api_usage.json). Rates: [embedding model](https://developers.openai.com/api/docs/models/text-embedding-3-small), [nano model](https://developers.openai.com/api/docs/models/gpt-5.4-nano).

## Execution limits and evidence

Python HTTP could not connect from the restricted agent environment. Real OpenAI requests were sent using the permitted curl client. Production indexing, retrieval, response parsing and quote checks were then exercised against those exact captured replies. No model outputs were fabricated. This verifies model access and pipeline processing, but does not verify an ordinary end-to-end Python HTTP run from this environment. Run `check` locally to verify that transport on a teammate's machine. Replay processing time excludes network time; no model latency result is claimed.

Reports:

- `reports/rag_embedding_build.json`: actual indexing usage and zero-change cache check.
- `reports/rag_pilot_initial_evaluation.json`: first prompt before corrections.
- `reports/rag_pilot_corrected_v1.json`: first prompt with bounded corrections.
- `reports/rag_pilot_evaluation.json`: final revised prompt, including retained failure.
- `reports/rag_paraphrase_evaluation.json`: additional retrieval probes.
- `reports/rag_api_usage.json`: all captured API token usage and estimated cost.

Public generation replies are retained locally under ignored `runtime/rag_api_replies/`; credentials are excluded. Tracked reports contain the contexts and accepted outputs; rejected raw outputs remain in the local replies.

## Next gate

The revised workflow above now separates clarification and source attachment. Before L4, evaluate it on new cases and review factual support at the claim level. Inspect P02's retrieved passages to determine whether query decomposition, hybrid retrieval or a second passage per project helps; compare any change on new development cases and reserve independent cases for the final benchmark. Keep the same cheap model while isolating system changes; compare a stronger model only if failures persist. Avoid repeatedly tuning against three examples and treating them as final evaluation.

The full catalogue has not been embedded. Institution-specific capability ownership, dataset access, researcher contacts and willingness remain unverified. Market investigation, emails, send approvals, industry agents and the HTML interface are not part of this pilot.
