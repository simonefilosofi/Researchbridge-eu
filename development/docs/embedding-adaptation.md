# Embedding adapter training experiment

## Decision

A small trained query adapter improved one held-out ranking from second to first. It did not improve top-five recovery, and BM25 already recovered every held-out seed project at rank one. Keep the main application unchanged. This is an exploratory learning experiment, not evidence that fine-tuning is generally better.

We trained a **linear residual adapter over frozen OpenAI embeddings**. We did not change the weights of `text-embedding-3-small` and did not fine-tune the answer-generation model. OpenAI does not expose fine-tuning for this embedding model. This corresponds to the lecture's learned-adapter approach rather than full encoder fine-tuning. See [OpenAI model capabilities](https://developers.openai.com/api/docs/models/text-embedding-3-small).

## Why this approach

The existing corpus already has 477 cached passage vectors from 250 projects. Training a separate query transformation reuses them, requires no new model download or PyTorch installation, and leaves the working application portable. It can test whether supervised retrieval adaptation helps before investing in a trainable local encoder. Full encoder fine-tuning remains a separate, unperformed experiment; [Sentence Transformers](https://www.sbert.net/docs/sentence_transformer/training_overview.html) documents that route.

## Data and separation

The existing pilot corpus remains fixed. Exclude projects returned or labelled in the preceding RAG and paraphrase evaluations. Select 80 different remaining projects with a fixed seed, assigning projects before query generation:

| Split | Projects | Queries |
|---|---:|---:|
| Training | 48 | 96 |
| Validation | 12 | 24 |
| Test | 20 | 40 |

Generate two English requests per project using the same inexpensive nano model: a similar-work request and a capability-seeking request. The source project is a provisional known positive for source recovery. Preserve supporting source sentences. Validate project IDs, query length, exact title/identifier/acronym leakage, sentence membership and duplicate queries. Permit one bounded generation correction; all API attempts are included in the usage audit.

Two batches required source-ID corrections. A separate correction was unnecessarily triggered because the acronym QUDITS matched the technical word qudits; validation was made case-sensitive before retrieval scores were computed. The unused correction remains in the cost audit.

**Limits:** these are synthetic queries generated from the documents being retrieved. They are not independent expert labels. Other projects may also be relevant, but only the seed project is judged positive. Splits are disjoint by project, not necessarily by topic, institution or consortium. All documents remain in the retrieval index, which is normal for a query/document retrieval benchmark. The catalogue itself is a curated pilot rather than a representative European sample. High BM25 scores indicate that many queries retain distinctive source terminology.

The query/source sample was inspected by the implementation assistant; no exhaustive or independent relevance review has been performed.

## What was trained

Let `Q` contain the normalised training-query vectors. For each query, the target `D` is the normalised mean of its seed project's passage vectors. Train a matrix `W` to minimise:

```text
||QW - (D - Q)||² + lambda * ||W||²
```

At retrieval time:

```text
adapted_query = normalise(query + strength * query @ W)
```

A small dual ridge-regression solve stores training anchors and coefficients instead of a full 1,536-by-1,536 matrix. The result is a learned linear transformation, not a hand-written query synonym list or a neural encoder update. There is no explicit hard-negative or contrastive training in this version.

The existing passage vectors stay unchanged. Rank projects by their best passage cosine similarity for both frozen and adapted query vectors. This preserves the previous one-passage-per-project ranking rule.

Before scoring, freeze a grid of three regularisation strengths (`0.1`, `1`, `10`) and three residual strengths (`0.25`, `0.5`, `1`). Select by validation MRR@10, with declared tie-breakers. Only then evaluate the selected nonzero adapter on the test queries. No settings were revised after inspecting test ranks.

## Results

The selected adapter uses ridge regularisation **10** and residual strength **1**.

| Test metric, 40 queries | BM25 | Frozen OpenAI embeddings | Trained query adapter |
|---|---:|---:|---:|
| Seed project ranked first | 100% | 97.5% | 100% |
| Seed project in top five | 100% | 100% | 100% |
| MRR@10 | Not measured beyond top five | 0.9875 | 1.0000 |

Only `101172888:capability`, a wave-energy project request, improved: rank two became rank one. The other 39 ranks were unchanged; none worsened. Validation MRR@10 increased from 0.9583 to 0.9792.

A paired bootstrap that keeps both queries from each test project together gives an exploratory 95% percentile interval of **0 to 0.0375** for the MRR@10 gain. It includes zero. With only one improved query and synthetic labels, we have not established a convincing general improvement.

The predeclared exploratory promotion gate passes, but that gate is not statistical evidence or automatic deployment approval. The application continues to use the original embeddings. A harder, independently reviewed evaluation is needed before adopting this adapter.

Local fitting and evaluation took approximately **10.4 seconds** in this run. This excludes API calls and is not a model latency benchmark. Generating the dataset, corrections and 160 query embeddings cost approximately **$0.03713** at the documented public rates. Training itself is local and has no API charge. Prior experiment costs are separate.

## Files and reproduction

- `scripts/prepare_embedding_adaptation.py`: project split freeze and synthetic query generation.
- `scripts/embedding_adapter.py`: cached query embeddings, ridge training, validation selection and test metrics.
- `data/evaluation/embedding_adaptation_split.json`: frozen project assignments and source sentences.
- `data/evaluation/embedding_adaptation_cases.json`: 160 frozen query/seed-project examples.
- `data/evaluation/embedding_adaptation_protocol.json`: objective, hyperparameter grid and selection rules frozen before scoring.
- `reports/embedding_adaptation_evaluation.json`: rankings, model selection, uncertainty and decision.
- `reports/embedding_adaptation_api_usage.json`: all actual API token usage and estimated cost.
- `runtime/query_adapter.json`: learned anchors and coefficients; local and ignored by Git.
- `runtime/embedding_adaptation_queries.json`: the 160 cached query vectors; local and ignored by Git.
- `runtime/embedding_adaptation_api_replay/`: public request/reply captures, without credentials; local and ignored.

On the current machine, repeat training/evaluation without API calls:

```sh
python3 scripts/embedding_adapter.py train --report runtime/embedding_adaptation_reproduction.json
python3 -m unittest discover -s tests -v
```

On another machine, first provision the catalogue and original document embedding cache following the [RAG pilot guide](rag-pilot.md). Then embed the existing frozen queries and train:

```sh
python3 scripts/embedding_adapter.py embed
python3 scripts/embedding_adapter.py train
```

Only `embed` makes paid requests in these commands. The two preparation commands below create a new dataset and can overwrite the frozen experiment inputs; use different output paths for a new experiment:

```sh
python3 scripts/prepare_embedding_adaptation.py freeze --specification runtime/new_adaptation_split.json
python3 scripts/prepare_embedding_adaptation.py generate --specification runtime/new_adaptation_split.json --output runtime/new_adaptation_cases.json
```

The agent's Python HTTP transport is restricted, so real API calls were made through the permitted curl client and exact replies processed by the production functions. Training and scoring then ran locally using cached vectors. Ordinary Python HTTP transport on a teammate's machine still needs its normal connectivity check.

## Next experiment

Keep this result and its limitations. Have teammates label a harder set of actual research requests, including related-but-wrong projects and genuine complementary needs. Avoid tuning the adapter further on these test projects. Then compare retrieval variants on a fresh split. Fine-tuning will not solve missing source evidence, partner willingness or factual errors in generated explanations.
