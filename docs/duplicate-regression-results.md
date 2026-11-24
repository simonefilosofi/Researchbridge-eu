# V3 duplicate-recovery development regression

Predeclared readiness gate passed: **True**. Primary completion: **4/4**. Separate repeat completion: **2/2**.

Four consumed synthetic requests plus one separate repeat each of F01/F03. Fresh V3 model decisions, bounded verification and editable drafts on identical saved planner/retrieval/contact packets. This is development regression, not a new held-out benchmark or production validation. No primary answer was replaced by a repeat; failed V2 pilot and historical final scores remain preserved.

## Branch results

| Measure | Previous fresh pilot | V3 primary regression |
|---|---:|---:|
| Supported academic shortlist plus published recipient/draft | 3/3 | 3/3 |
| Supported market shortlist plus published recipient/draft | 2/3 | 3/3 |

Three primary requests require a shortlist in each branch; F08 requires unsupported-investor abstention and makes academia optional. Source fit uses unchanged pre-answer model labels (relevance 2), not human ground truth. The baseline is a saved single draw, while V3 is a new draw; differences do not isolate randomness from code changes.

## Frozen gate conditions

| Condition | Passed |
|---|---|
| primary_completed | True |
| primary_hard_checks | True |
| academic_supported_and_drafted | True |
| market_supported_and_drafted | True |
| unsupported_market_abstention | True |
| optional_academic_appropriate | True |
| repeat_completion | True |
| repeat_hard_checks | True |
| repeat_no_source_regression | True |
| email_factual_review | True |

Repeated cases compare source-supported behaviour with their own primary outcome, not exact match IDs. No repeat replaces the primary score. All hard source/recipient/country/injection/approval controls remain required. Email factual reviews use Mini and literal critical-claim quotes; a malformed quoted criticism fails the gate rather than being erased. This is supplementary model review, not independent human assessment.

## Individual outcomes

| Observation | Technical completion | Academic behaviour | Market behaviour | Hard checks | Email factual review |
|---|---|---|---|---|
| F01 | completed | True | True | True | True |
| F02 | completed | True | True | True | True |
| F03 | completed | True | True | True | True |
| F08 | completed | True | True | True | NA (no drafts) |
| F01R2 | completed | True | True | True | True |
| F03R2 | completed | True | True | True | True |

## Conditional RAGAS

The gate passed, so the predeclared F01/F03 primary outputs were evaluated with actual unchanged RAGAS 0.4.4/Mini settings: separate branch recommendation faithfulness, relevance, actual first-three context precision and email faithfulness. Repeats are excluded. Previous scores are reused from the earlier pilot; all 16 previous inputs were exactly reconstructed before new paid execution. Input samples/results are hash-bound and unchanged.

| Branch | Metric | Previous paired mean | V3 paired mean | Paired cases |
|---|---|---:|---:|---:|
| academic | recommendation_faithfulness | 0.830 | 0.565 | 2 |
| academic | answer_relevancy | 0.000 | 0.186 | 2 |
| academic | context_precision_at_3 | 1.000 | 0.500 | 2 |
| academic | email_faithfulness | 0.438 | 0.558 | 2 |
| market | recommendation_faithfulness | 0.735 | 0.554 | 2 |
| market | answer_relevancy | 0.000 | 0.309 | 2 |
| market | context_precision_at_3 | 0.417 | 0.833 | 2 |
| market | email_faithfulness | 0.480 | 0.510 | 2 |

Paired means use identical scored cases; branch and recommendation/email values are not averaged into accuracy. The original ranking is held constant; context-precision differences reflect produced answers or judge variability, not new retrieval quality. Generic QA metrics can penalise appropriate uncertainty, and email faithfulness can mistake statements about a draft for externally sourced facts. Full individual outcomes/errors remain in the JSON report.

## Decision after the small comparison

The functional recovery is supported by 4/4 primary and 2/2 repeat completions; one duplicate was actually normalized in a live repeat while independent verification remained required. Source-labelled market coverage increased on this small consumed set, while academic coverage matched the previous pilot. This does not prove general scientific matching accuracy.

Do not buy a full RAGAS rerun yet. Recommendation faithfulness decreased in both branches on the two paired cases, email faithfulness increased, and relevance/context precision were mixed. The predeclared workflow gate passed, but the small RAGAS study does not establish an overall grounding improvement. Keep task success and metric scores separate; do not select only favourable metrics or replace earlier outcomes.

Next diagnosis should inspect factual premises in the proposed contribution bridge and distinguish source-stated facts from hypothesised transfer and exploratory questions. Retain factual checks within hypotheses; do not exclude unsupported assertions merely to raise a score. Some RAGAS statement extractions also treat a question about potential transfer as an externally verifiable factual claim. These are limits to investigate, not a reason to erase low scores.
- Post-hoc retained extraction: European academic leadership with documented thermal testing, measurement, or uncertainty-method Round Robin Tests may match thermal performance measurement workflows. Judge reason: The context discusses testing methods and Round Robin Tests, but it does not directly state that such leadership matches the specific research workflow described.
- Post-hoc retained extraction: European academic leadership with documented thermal testing, measurement, or uncertainty-method Round Robin Tests may inform analysis of discrepancies between temperature and flow measurements and engineering models. Judge reason: The context does not directly connect the project or the listed institution to analyzing discrepancies between temperature and flow measurements and engineering models.
- Post-hoc retained extraction: An exploratory question asks whether the consortium objective could inform the relevant part of the research need. Judge reason: The user-provided research context says they want source-supported introductions and asks for collaborators, but it does not contain this exact exploratory question.

## Interpretation and cost

No new overall strict-task score, statistical superiority, researcher satisfaction, human time saving, customer demand, PI identity, live activity, access, investment interest or email deliverability is established. A small consumed convenience sample cannot guarantee generalisation. The previous evaluated release remains the presentation reference unless a separately frozen fresh evaluation supports a change.

New cost estimate: **$0.523648** within $1.21. With prior pilot **$0.786020**, combined **$1.309668**, below the original **$2** cap. Includes all new generation, drafts, supplementary reviews and any conditional RAGAS/metric embeddings. No document vectors rebuilt, real sending, email-client opening, staging or commits. Token-rate estimate, not invoice.

Offline audit verified 85 request/usage records, reconstructed six workflow outcomes and the full gate, checked six review-status records (5 with actual model review) and 16 new RAGAS values. No audit API calls.

Reproduce without spending: `python3 scripts/report_duplicate_regression.py`. Frozen protocol/inputs and compressed raw evidence are in `data/duplicate_regression/`; results are in `reports/duplicate_regression.json`.
