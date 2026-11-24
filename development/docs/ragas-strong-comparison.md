# RAGAS with a stronger judge: results and resource limits

The application answers did not change. This tests how RAGAS grades the same saved answers with GPT-5.4 instead of GPT-5.4 Mini. Original Mini results and the 7/10 strict / 4/8 outreach-ready workflow benchmark remain unchanged.

## Initial equal-limit trial

The first protocol kept the same 4,096-token faithfulness allowance as Mini. Four consecutive NLI responses hit that cap, yielding no valid faithfulness scores. All eight physical calls, their partial outputs and their $0.4917425 estimated cost are preserved in data/ragas_judge_comparison and reports/ragas_judge_comparison.json. The process was stopped between completed provider requests, without interrupting or losing an active request. This arm demonstrates a completion/resource problem; it cannot establish better or worse faithfulness.

## Separately frozen technical follow-up

The follow-up raises only Strong faithfulness generation to 8,192 output tokens. Its prompts, actual RAGAS 0.4.4 algorithms, readable text, canonical sources, user context and reasoning effort remain unchanged. Mini used 4,096. Therefore faithfulness is a practical model-plus-output-allowance comparison, not a pure model-only causal experiment.

Answer relevance and no-reference context precision keep the same 768-token limit and exact raw-JSON inputs used with Mini. The embedding encoder remains text-embedding-3-small. No application generation, retrieval, contact enrichment, training or document-vector rebuild occurred. No custom Strong grades were repurchased.

All ten consumed synthetic requests remain in the case table, with nine recommendation cases eligible for faithfulness/context precision and ten for relevance. All first outcomes and errors are retained; no provider/parser retries. A single cumulative $3 cap covers BOTH initial failures and the follow-up. Budget stops and missing coverage remain explicit.

## Paired results

| Metric | Mini | Stronger | Difference | Paired / applicable | Errors or missing |
|---|---:|---:|---:|---:|---:|
| Faithfulness, readable text | 0.738 | 0.591 | -0.147 | 9/9 | 0 |
| Answer relevance, raw JSON | 0.396 | 0.582 | 0.187 | 10/10 | 0 |
| No-reference context precision, raw JSON | 1.000 | 0.313 | -0.687 | 5/9 | 4 |

Means use exactly the same successfully scored cases in both arms. A score is not a task-success percentage, and different metrics must not be averaged into a new accuracy number. See the explicit missing/error cases below.

## Case details

| Case | Metric | Mini | Stronger | Error |
|---|---|---:|---:|---|
| N01 | Faithfulness, readable text | 0.700 | 0.795 |  |
| N01 | Answer relevance, raw JSON | 0.339 | 0.696 |  |
| N01 | No-reference context precision, raw JSON | 1.000 | 0.591 |  |
| N02 | Faithfulness, readable text | 0.689 | 0.679 |  |
| N02 | Answer relevance, raw JSON | 0.279 | 0.707 |  |
| N02 | No-reference context precision, raw JSON | 1.000 | 0.077 |  |
| N03 | Faithfulness, readable text | 0.750 | 0.440 |  |
| N03 | Answer relevance, raw JSON | 0.301 | 0.000 |  |
| N03 | No-reference context precision, raw JSON | 1.000 | 0.196 |  |
| N04 | Faithfulness, readable text | 0.560 | 0.812 |  |
| N04 | Answer relevance, raw JSON | 0.240 | 0.694 |  |
| N04 | No-reference context precision, raw JSON | 1.000 | 0.611 |  |
| N05 | Faithfulness, readable text | 0.880 | 0.521 |  |
| N05 | Answer relevance, raw JSON | 0.472 | 0.732 |  |
| N05 | No-reference context precision, raw JSON | 1.000 | 0.091 |  |
| N06 | Faithfulness, readable text | NA | NA |  |
| N06 | Answer relevance, raw JSON | 0.673 | 0.675 |  |
| N06 | No-reference context precision, raw JSON | NA | NA |  |
| N07 | Faithfulness, readable text | 0.759 | 0.508 |  |
| N07 | Answer relevance, raw JSON | 0.395 | 0.422 |  |
| N07 | No-reference context precision, raw JSON | 1.000 | NA | RuntimeError: Request reservation would exceed the development spending ceiling. |
| N08 | Faithfulness, readable text | 0.472 | 0.453 |  |
| N08 | Answer relevance, raw JSON | 0.412 | 0.444 |  |
| N08 | No-reference context precision, raw JSON | 0.500 | NA | Not executed |
| N09 | Faithfulness, readable text | 1.000 | 0.455 |  |
| N09 | Answer relevance, raw JSON | 0.476 | 0.737 |  |
| N09 | No-reference context precision, raw JSON | 1.000 | NA | Not executed |
| N10 | Faithfulness, readable text | 0.833 | 0.654 |  |
| N10 | Answer relevance, raw JSON | 0.370 | 0.717 |  |
| N10 | No-reference context precision, raw JSON | 1.000 | NA | Not executed |

## Interpretation

Higher scores mean the evaluator assigned higher values to unchanged answers. They are not product improvements. Lower context precision may be useful stricter rejection of weak evidence, or it may be grader error. Without independent human labels, neither direction establishes that one evaluator is correct.

Faithfulness measures inferred support for extracted statements, not whether a partner is scientifically suitable. RAGAS uses the changed model for both statement extraction and NLI verdicts, so differences can reflect changed statement granularity as well as different truth judgements. Outreach questions and self-referential claims about what a draft says can still be penalised because research sources do not contain the draft itself. No-reference context precision measures answer-conditioned usefulness over a mixed candidate pool, not exhaustive recall or collaboration-fit accuracy. Answer relevance uses generated-question embedding similarity, not full task compliance.

Concrete judge limitations: in N05 the stronger statement extractor produced 121 statements. Its NLI rejected "The answer presents Ghent University as a potential research discussion contact" while explaining that the context supports Ghent as a contact but does not contain the actual answer. In N09 it rejected "The individual contribution of Hellenic Mediterranean University needs confirmation" because the context does not specify that contribution. Such meta-statement/uncertainty judgements should not be automatically counted as demonstrated product hallucinations. The retained raw outputs allow inspection; none of these grades was overwritten.

This is a small, synthetic, previously consumed convenience sample with single grader draws. Stochastic variability is not separated from model changes. Faithfulness additionally changes output allowance. Do not claim population accuracy, customer validation, or proof that a more expensive model is automatically reliable.

## Cost and reproducibility

Initial failed trial: $0.491742. Follow-up: $2.460746. **Cumulative new estimate: $2.952488**, below $3; prior Mini spending is separate and unchanged. No uncertain usage.

Offline verification checked 192 follow-up provider payload/usage records, exact returned models/output caps and 24 metric values against raw responses and embeddings, plus unchanged frozen inputs and original scores. No audit API requests.

Rebuild this audit and report without API calls: `python3 scripts/report_ragas_strong.py`. Frozen inputs, protocols and portable evidence are in data/ragas_strong_comparison. The earlier equal-limit failure has its own archive. RAGAS dependencies remain optional evaluation-only packages in ignored runtime/ragas_env; the application still uses its existing backend.

[Official GPT-5.4 model/pricing](https://developers.openai.com/api/docs/models/gpt-5.4), [RAGAS metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/).
