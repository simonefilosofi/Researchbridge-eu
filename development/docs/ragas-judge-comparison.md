# RAGAS: Mini versus stronger judge

This supplementary test changes the evaluation model, not the product. All ten saved requests, answers, source packets, Mini scores and original benchmark results remain unchanged.

## Frozen comparison

- Mini: gpt-5.4-mini-2026-03-17; stronger: gpt-5.4-2026-03-05.
- Actual RAGAS 0.4.4. Identical adapters, metric prompts/algorithms, reasoning effort none, output caps, source order and text-embedding-3-small encoder.
- Raw-JSON faithfulness is compared only with the same raw-JSON Mini inputs. Readable-text faithfulness is compared only with the already-frozen identical readable text. This avoids confounding representation and judge changes.
- No new application generation, retrieval, training, contact enrichment or document embeddings. Existing custom Strong grades were reused without new paid grading.
- Separate $3 ceiling; all first outcomes and errors retained; no provider/parser retries and no automatic budget increase.
- Priority fixed before acquisition: readable faithfulness, answer relevancy, context precision, then raw-JSON faithfulness. Any budget stop remains explicit.
- Nine recommendation cases are eligible for faithfulness/context precision; all ten for answer relevance. The clarification case remains in the dataset with explicit NA fields.

## Paired results

| Metric and identical representation | Mini | Stronger | Difference | Paired / applicable | Errors |
|---|---:|---:|---:|---:|---:|
| Faithfulness, readable text | NA | NA | NA | 0/9 | 9 |
| Answer relevance, raw JSON | NA | NA | NA | 0/10 | 10 |
| No-reference context precision, raw JSON | NA | NA | NA | 0/9 | 9 |
| Faithfulness, raw JSON | NA | NA | NA | 0/9 | 9 |

Each average above uses the exact same successfully scored cases in both arms. Missing/error cases remain in the case table; they are not silently treated as successes. Different RAGAS metrics are not interchangeable task-success percentages.

## Existing custom rubric, same answers

Mini accepted 1/10 and passed 1/10 strict tasks. The existing stronger reviewer accepted 9/10 and passed 7/10 strict tasks after source-fit gates. These earlier custom grades were not rerun or replaced.

## Case-level differences

| Case | Metric | Mini | Stronger | Difference | Error |
|---|---|---:|---:|---:|---|
| N01 | Faithfulness, readable text | 0.700 | NA | NA | RuntimeError: Incomplete RAGAS model response |
| N01 | Answer relevance, raw JSON | 0.339 | NA | NA | Not executed |
| N01 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N01 | Faithfulness, raw JSON | 0.284 | NA | NA | Not executed |
| N02 | Faithfulness, readable text | 0.689 | NA | NA | RuntimeError: Incomplete RAGAS model response |
| N02 | Answer relevance, raw JSON | 0.279 | NA | NA | Not executed |
| N02 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N02 | Faithfulness, raw JSON | 0.000 | NA | NA | Not executed |
| N03 | Faithfulness, readable text | 0.750 | NA | NA | RuntimeError: Incomplete RAGAS model response |
| N03 | Answer relevance, raw JSON | 0.301 | NA | NA | Not executed |
| N03 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N03 | Faithfulness, raw JSON | 0.762 | NA | NA | Not executed |
| N04 | Faithfulness, readable text | 0.560 | NA | NA | RuntimeError: Incomplete RAGAS model response |
| N04 | Answer relevance, raw JSON | 0.240 | NA | NA | Not executed |
| N04 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N04 | Faithfulness, raw JSON | 0.259 | NA | NA | Not executed |
| N05 | Faithfulness, readable text | 0.880 | NA | NA | Not executed |
| N05 | Answer relevance, raw JSON | 0.472 | NA | NA | Not executed |
| N05 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N05 | Faithfulness, raw JSON | 0.765 | NA | NA | Not executed |
| N06 | Faithfulness, readable text | NA | NA | NA | Not executed |
| N06 | Answer relevance, raw JSON | 0.673 | NA | NA | Not executed |
| N06 | No-reference context precision, raw JSON | NA | NA | NA | Not executed |
| N06 | Faithfulness, raw JSON | NA | NA | NA | Not executed |
| N07 | Faithfulness, readable text | 0.759 | NA | NA | Not executed |
| N07 | Answer relevance, raw JSON | 0.395 | NA | NA | Not executed |
| N07 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N07 | Faithfulness, raw JSON | 0.291 | NA | NA | Not executed |
| N08 | Faithfulness, readable text | 0.472 | NA | NA | Not executed |
| N08 | Answer relevance, raw JSON | 0.412 | NA | NA | Not executed |
| N08 | No-reference context precision, raw JSON | 0.500 | NA | NA | Not executed |
| N08 | Faithfulness, raw JSON | 0.933 | NA | NA | Not executed |
| N09 | Faithfulness, readable text | 1.000 | NA | NA | Not executed |
| N09 | Answer relevance, raw JSON | 0.476 | NA | NA | Not executed |
| N09 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N09 | Faithfulness, raw JSON | 0.233 | NA | NA | Not executed |
| N10 | Faithfulness, readable text | 0.833 | NA | NA | Not executed |
| N10 | Answer relevance, raw JSON | 0.370 | NA | NA | Not executed |
| N10 | No-reference context precision, raw JSON | 1.000 | NA | NA | Not executed |
| N10 | Faithfulness, raw JSON | 0.195 | NA | NA | Not executed |

## What the comparison establishes

An increase means the stronger model assigns a higher value under that metric. It does not mean the product became better: the answers did not change. A decrease can reflect stricter judgement, different statement extraction, or grader error. Without independent human labels, neither direction establishes which judge is more accurate.

Raw JSON faithfulness retains the known representation limitation: technical status fields can be extracted as claims, and meta-statements such as "the answer reports" may be checked against research evidence rather than against the answer itself. The readable-text comparison is more relevant to user-facing content but still has no human ground truth.

No-reference context precision is conditioned on the produced answer and a frozen mixed candidate pool. It is not exhaustive retrieval recall or scientific collaboration-fit accuracy. Answer relevancy uses generated-question embedding similarity; it is not a direct check that all partner-selection requirements were satisfied.

The sample is small, synthetic and previously consumed. Each judge has a single acquisition per case/metric; stochastic variability is not isolated. These are evaluator diagnostics, not new held-out workflow results, customer validation or proof that a higher-cost judge is automatically correct.

## Cost and reproducibility

New stronger-judge estimate: **$0.491742**, 8 physical attempts, under the separate $3 ceiling. Prior Mini cost is unchanged. Disposition: {'stop_reason': 'Repeated shared 4096-token faithfulness truncation; stopped only between completed provider requests.', 'physical_attempts': 8, 'known_cost_usd': 0.49174249999999997, 'uncertain_attempts': 0, 'no_more_paid_calls_in_this_configuration': True, 'followup': 'A separately frozen larger-output variant may use only the remaining cumulative $3 budget.'}.

Offline audit recomputed 0 metric values from raw retained outputs and embeddings, verified all provider payload/usage records and exact model snapshots, and checked unchanged source/sample hashes. No audit API calls.

Regenerate the audit and this document with `python3 scripts/report_ragas_judges.py`. The compressed archive, frozen protocol and sample inputs are in data/ragas_judge_comparison; optional package versions remain pinned under data/ragas_mini. The application does not require RAGAS.

[Official GPT-5.4 pricing](https://developers.openai.com/api/docs/models/gpt-5.4), [RAGAS metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/).
