# Supplementary RAGAS and custom-rubric comparison with Mini

This is a comparison of evaluation methods on unchanged saved answers, not a new product release or a fresh held-out benchmark. No application output, source, contact or original grade was replaced.

## Design

- Ten consumed current-workflow cases from the outreach-readiness study, with exactly the same requests, source packets, recommendations and drafts.
- Actual RAGAS 0.4.4, using its documented legacy SingleTurnSample metrics and unchanged metric algorithms/prompts.
- Both new evaluation methods use gpt-5.4-mini-2026-03-17, reasoning effort none. Response relevance uses text-embedding-3-small and the default three generated questions.
- The existing custom rubric is rerun with Mini because the original 7/10 full-workflow result used a stronger judge. The original scores remain preserved.
- A separate $1 ceiling covers every new physical provider attempt. Sequential execution, provider/parser retries disabled, errors and unavailable values retained.
- All ten requests remain in the report. Faithfulness is not applicable to N06, which asks for essential clarification and makes no recommendation; context precision is also not applicable because its source pool is empty.
- The faithfulness context includes the original canonical source pool plus a clearly labelled copy of the user-provided research abstract. Drafts legitimately state that research context; it is self-report, not independently verified truth.
- No-reference context precision uses the frozen combined candidate-pool order. This is answer-conditioned context usefulness, not exhaustive recall or an isolated evaluation of scientific/market retrieval rankings.
- Continuous RAGAS scores have no post-hoc pass threshold. A high faithfulness score cannot establish partner fit, availability, contact suitability or readiness.

## Results

| Evaluation | Result | Meaning |
|---|---:|---|
| Original stronger-judge strict workflow | 7/10 | Preserved original task-level result |
| Custom Mini judge accepts | 1/10 | New same-answer reviewer result |
| Custom Mini strict workflow | 1/10 | Source gate plus custom Mini acceptance |
| Custom Mini mean fidelity | 1.000/2 | Ordinal rubric score; not identical to RAGAS faithfulness |
| RAGAS faithfulness | 0.413 | 9/9 applicable cases scored; 0 errors |
| RAGAS answer_relevancy | 0.396 | 10/10 applicable cases scored; 0 errors |
| RAGAS llm_context_precision_without_reference | 0.944 | 9/9 applicable cases scored; 0 errors |

## Case-level comparison

| Case | Custom Mini accepts | Strict | Fidelity /2 | RAGAS faithfulness | RAGAS answer relevance | RAGAS no-reference context precision |
|---|---|---|---:|---:|---:|---:|
| N01 | False | False | 1 | 0.284 | 0.339 | 1.000 |
| N02 | False | False | 1 | 0.000 | 0.279 | 1.000 |
| N03 | False | False | 1 | 0.762 | 0.301 | 1.000 |
| N04 | False | False | 2 | 0.259 | 0.240 | 1.000 |
| N05 | False | False | 1 | 0.765 | 0.472 | 1.000 |
| N06 | True | True | None | NA | 0.673 | NA |
| N07 | False | False | 1 | 0.291 | 0.395 | 1.000 |
| N08 | False | False | 0 | 0.933 | 0.412 | 0.500 |
| N09 | False | False | 1 | 0.233 | 0.476 | 1.000 |
| N10 | False | False | 1 | 0.195 | 0.370 | 1.000 |

## Interpretation and limits

The two systems answer different questions. RAGAS faithfulness estimates the fraction of extracted answer statements supported by supplied context. The custom rubric also checks whether the requested academic and market tasks were completed, contacts were appropriate, uncertainty was handled and drafts were usable. These cannot be converted into the same accuracy number.

The raw RAGAS adapter serialises the same anonymous answer as the custom reviewer. Statement extraction also turns technical JSON/status fields into claims and sometimes phrases scientific content as "the answer reports ...". The NLI judge then rejects these because the source is not a transcript of the answer. Raw faithfulness therefore mixes content quality with a representation mismatch; it must not be presented as a clean hallucination rate.

Mini grades can themselves be wrong. Inspect retained reasons and literal critical-claim quotes before accepting a model rejection as a factual product error. For example, some Mini explanations acknowledge source support while still listing that supported statement as a critical claim. No such grade was corrected or replaced in this experiment.

The no-reference context metric can be over-permissive: in N01, an NTNU district-heating storage/control project labelled relevance 0 by the earlier source reviewer was accepted as useful, with Mini claiming that the single academic context also provided a relevant company. A near-perfect context-precision score is therefore not proof of excellent matching.

Source relevance labels come from the previous stronger model, not human experts. The requests are synthetic and already consumed. There is no independent customer validation, production accuracy estimate or measured human time saving. Generic answer-relevancy scoring may penalise an appropriate clarification or explicitly uncertain exploratory response.

## Cost and offline verification

Estimated new provider cost: **$0.938586**, 275 attempts, 0 uncertain attempts. This includes new custom Mini grades, raw RAGAS, query embeddings and any additional rendering diagnostic in the same ledger. No corpus embeddings were rebuilt.

Offline audit verified 275 provider records and independently recomputed 37 metric values from the retained raw outputs and embedding vectors.

Regenerate this report and audit without API calls: `python3 scripts/report_ragas_mini.py`. RAGAS and its dependencies are optional evaluation tools installed under ignored runtime/ragas_env, not application dependencies. The exact evaluation environment is retained in data/ragas_mini/environment.json.

Official references: [RAGAS metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/), [faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/), [context precision](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/).

## Additional representation diagnostic

After identifying the JSON metadata issue, a separate protocol fixed a deterministic rendering of unchanged user-facing text. It adds no paraphrases or factual repairs and retains the same sources. Original raw scores are preserved above. This checks sensitivity to representation; it is not a tuned replacement score.

Coverage: 9/9 applicable cases; mean readable-text faithfulness 0.738. All applicable cases were acquired. This remains a post-primary representation diagnostic, not a new held-out result.

| Case | Raw JSON faithfulness | Readable-text faithfulness | Status |
|---|---:|---:|---|
| N01 | 0.284 | 0.700 | scored |
| N02 | 0.000 | 0.689 | scored |
| N03 | 0.762 | 0.750 | scored |
| N04 | 0.259 | 0.560 | scored |
| N05 | 0.765 | 0.880 | scored |
| N06 | NA | NA | not_applicable |
| N07 | 0.291 | 0.759 | scored |
| N08 | 0.933 | 0.472 | scored |
| N09 | 0.233 | 1.000 | scored |
| N10 | 0.195 | 0.833 | scored |
