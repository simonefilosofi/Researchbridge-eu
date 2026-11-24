# Separate academia and market evaluation — offline preparation

No paid calls or RAGAS scoring were performed. The following numbers are reconstructed from the previous frozen contribution-release answers and pre-answer model source labels. They do not evaluate the new compatibility candidate and do not replace the historical 8/10 strict result.

## Historical branch diagnostics

| Measure | Academia | Market |
|---|---:|---:|
| Requested shortlists | 8/8 | 8/8 |
| Source-supported shortlists | 7/8 | 7/8 |
| Public email and generated draft | 8/8 | 8/8 |
| Source-supported plus email and draft | 7/8 | 7/8 |
| Appropriate source/control behaviour, including non-shortlist cases | 9/10 | 9/10 |
| Mean retrieval precision@3 | 0.667 | 0.500 |
| Retrieval hit@3 | 1.000 | 0.750 |
| Mean recall@3 within labelled current/baseline union | 0.386 | 0.389 |

Eight cases request a shortlist in each branch. One asks for clarification; another requires unsupported market-mandate abstention and makes academia optional. Thus 8/8 emails/drafts does not imply 8/8 suitable matches. Source-supported plus email/draft is a branch diagnostic, not the full custom-judge strict acceptance rule.

Academic retrieval has a relevant result among the first three on all eight requests. Market retrieval does so on six. Selection considers more than three candidates, so its supported-selection count can exceed top-three retrieval hits. Precision@3 counts relevance-2 labels with denominator fixed at three; relevance-1 topical matches are not positives. Recall is limited to the labelled current/baseline union, not the full corpus. Labels are model judgements, not human truth.

## Paired keyword baseline

| Branch | Source-supported shortlists | Source-supported plus email/draft | Mean retrieval precision@3 |
|---|---:|---:|---:|
| Academic | 6/8 | 4/8 | 0.542 |
| Market | 5/8 | 5/8 | 0.375 |

## New candidate: implemented, not yet quality-evaluated

- The verifier reports whether the activity is documented, whether inputs/materials/workflows are compatible, whether a material method gap remains, and whether the contribution is direct, complementary or topic-only. Code rejects unsupported/incompatible/topic-only proposals even when accept=true. A source-indexed compatibility quote and explanation are retained.
- Optional branches require strength-3 selection and independently reviewed direct contribution. Unrequested branches return no lead. Classification uses the actual user request, never benchmark expected-behaviour labels. Required branches still allow useful complementary methods. Missing confirmed willingness/access alone does not invalidate a method.
- Detail popups separate literal documented evidence, a potential contribution to investigate, and what needs confirmation. Email drafting remains separate and subject to human review. No new provider calls, contact harvesting, embedding rebuild or model training.

These are hypothesis-driven changes. More abstention can improve precision while reducing coverage. Model compatibility judgements can still be wrong; deterministic gates verify their contract, not scientific truth. The prior 8/10 score belongs to the previous archived version. No consumed final request is silently replaced or treated as a fresh test.

## RAGAS preparation

Prepared 40 branch/arm observations and 32 bound email samples. `data/branch_evaluation/ragas_inputs.json` contains RAGAS SingleTurnSample-compatible user_input, response and retrieved_contexts payloads, plus applicability and branch/output-unit metadata. The file contains inputs, not scores.

Recommendation rendering retains exact visible text, contacts and caveats; it omits internal status/ID/usage serialization. The copied source-reader background description is retained in full as context, rather than duplicated into the answer and diluting its generated claims. New structured sections follow their visible wording. No paraphrasing or factual repair. Original requests are retained; relevance uses a clearly labelled branch-task projection from the archived planner need, so the academia answer is not penalised for omitting the market answer.

Faithfulness uses the retained branch assessment sources plus labelled user research self-report. Email faithfulness uses its bound source/contact, user research and fictional sender details from archived request-building code, never reference facts extracted from the generated draft. Context precision uses the actual branch retrieval order and does not filter to the chosen match. The metric remains answer-conditioned usefulness, not exhaustive recall. Email context precision is not reported as a separate trivial one-source score.

Clarification, optional-branch compliance and appropriate abstention stay in task checks; generic answer relevance is NA when no recommendation is made. Every returned recommendation is scored, including optional or inappropriate ones, so weak optional leads are not hidden. Keep every NA/error and report scored/applicable denominators. Recommendation and email faithfulness must remain separate, alongside academia/market splits; never average these into a new accuracy score.

Before paid evaluation, freeze judge model, encoder, output allowances, RAGAS version, samples and spending cap. Re-evaluate old and candidate answers under this same adapter and identical settings on predeclared requests. Consumed cases can support a paired development diagnostic; a fresh quality claim needs fresh requests. Previously mixed raw-JSON RAGAS values are not directly comparable. Existing RAGAS prompts/algorithms should remain unchanged.

## Reproduce without API spending

```sh
python3 scripts/prepare_branch_evaluation.py
python3 -m unittest tests.test_branch_evaluation tests.test_contribution_matching
```

Structured metrics and scored/applicable counts: `reports/branch_evaluation_preparation.json`. New candidate hashes: `data/branch_evaluation/candidate_manifest.json`. The existing professor submission folder/ZIP retains the evaluated previous release; it was not overwritten with this ungraded candidate. No files were committed or staged.
