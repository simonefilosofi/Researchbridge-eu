# Paired branch pilot: compatibility candidate versus previous release

Four previously consumed synthetic requests, with fresh previous/candidate decisions and email drafts on the same frozen planned retrieval packets. This is a small development diagnostic, not a new final benchmark, real researcher study or production accuracy estimate. No product/prompt tuning or replacement of first outcomes occurred during the pilot.

The previous implementation is loaded from its archived three changed modules; shared dependencies and public source/contact facts are hash-checked. Candidate request-scope context is part of its implemented contract. Generation order alternates by case. Planning, retrieval and document embeddings are not rerun. The existing source labels are reused unchanged; there is no new custom overall judge or strict 8/10 score.

**Decision: do not promote this candidate on this pilot.** The previous version completed 4/4; the candidate completed 2/4. Both candidate failures rejected repeated proposal IDs. Only the forest request has produced outputs on both sides for paired RAGAS. Any apparently higher candidate metric is therefore a one-request observation, not general improvement. Fix duplicate-proposal handling under the existing source/compatibility gates before another quality comparison; preserve these first failures as development evidence.

## Source fit and outreach coverage by branch

| Branch / version | Source-supported requested shortlists | Published email + draft | Supported plus email/draft | Expected source/control behaviour |
|---|---:|---:|---:|---:|
| academic / previous | 3/3 | 3/3 | 3/3 | 4/4 |
| academic / candidate | 1/3 | 1/3 | 1/3 | 2/4 |
| market / previous | 2/3 | 3/3 | 2/3 | 3/4 |
| market / candidate | 1/3 | 1/3 | 1/3 | 2/4 |

Fresh technical completion: previous **4/4**, candidate **2/4**. RAGAS means cover only produced/scored outputs and must not conceal technical failures.

- candidate F01: Unknown or repeated contribution proposal
- candidate F03: Unknown or repeated contribution proposal

Three requests require a shortlist in each branch; the fourth requires unsupported-investor abstention and makes academia optional. No recommendation is not a perfect RAGAS score: task/source checks retain missing required answers and weak optional recommendations. Coverage is reported independently of faithfulness.

## Actual RAGAS 0.4.4, Mini judge

| Branch | Metric | Previous paired mean | Candidate paired mean | Paired observations | Scored/applicable previous; candidate |
|---|---|---:|---:|---:|---|
| academic | recommendation_faithfulness | 0.762 | 0.733 | 1 | 4/4; 1/1 |
| academic | answer_relevancy | 0.000 | 0.413 | 1 | 4/4; 1/1 |
| academic | context_precision_at_3 | 0.833 | 1.000 | 1 | 4/4; 1/1 |
| academic | email_faithfulness | 0.609 | 0.609 | 1 | 4/4; 1/1 |
| market | recommendation_faithfulness | 0.619 | 0.840 | 1 | 3/3; 1/1 |
| market | answer_relevancy | 0.000 | 0.672 | 1 | 3/3; 1/1 |
| market | context_precision_at_3 | 1.000 | 1.000 | 1 | 3/3; 1/1 |
| market | email_faithfulness | 0.444 | 0.381 | 1 | 3/3; 1/1 |

Paired means use identical successfully scored case IDs. Compare only within a row; missing coverage and all individual results remain in the JSON report. Separate branches and email/recommendation units are never averaged into an accuracy number.

Context precision uses the actual first three retrieved contexts, not only selected evidence; it is an answer-conditioned usefulness metric on that fixed prefix. The branch ranking is held constant, so changes can arise from selected-answer differences or judge randomness, not improved retrieval. Faithfulness includes full retained branch assessment evidence and labelled user research context. Email grounding includes its bound source/contact and sender details from the retained request fixture. No facts are derived from generated answers to repair references.

The same deterministic text adapter is used in both arms: visible generated claims, selected source quotations, contact cautions and hypotheses; copied source-reader background panels remain evidence instead of duplicating them into the answer. Relevance uses a documented branch-task projection, not the full two-branch question. Every returned optional recommendation remains eligible. These settings differ from old mixed raw-JSON RAGAS; old scores must not be treated as a paired product comparison.

## Individual first outcomes

| Case | Branch | Version | Returned IDs | Source-supported shortlist | Public email/draft |
|---|---|---|---|---|
| F01 | academic | previous | academic:101295795 | True | True |
| F01 | market | previous | cordis:889371758:RO | True | True |
| F01 | academic | candidate | none | False | False |
| F01 | market | candidate | none | False | False |
| F02 | academic | previous | academic:101039795 | True | True |
| F02 | market | previous | cordis:984682406:FI | True | True |
| F02 | academic | candidate | academic:101039795 | True | True |
| F02 | market | candidate | cordis:984682406:FI | True | True |
| F03 | academic | previous | academic:101274130 | True | True |
| F03 | market | previous | cordis:968054472:DE | False | True |
| F03 | academic | candidate | none | False | False |
| F03 | market | candidate | none | False | False |
| F08 | academic | previous | academic:101094853 | True | True |
| F08 | market | previous | none | False | False |
| F08 | academic | candidate | none | False | False |
| F08 | market | candidate | none | False | False |

## Errors and limits

All applicable metric observations completed; no errors were replaced or regraded.

### Post-hoc email-judge illustration (scores unchanged)

In the first previous-version market email, RAGAS rejected a statement about the message subject because the external context does not contain that subject. It also rejected a statement that the message asks an exploratory question because the context does not contain the message wording. These retained reasons illustrate residual self-reference/intent-extraction problems even after removing answer JSON. This qualitative inspection does not establish every rejected claim is correct, and no score, input or applicability was changed.
- Extracted statement: The message is addressed to info@allengra.eu with the subject "Research discussion: Organisation". Judge reason: The context mentions the published contact record email info@allengra.eu, but it does not mention any subject line for a message.
- Extracted statement: Demo Researcher from a university research team is asking for an exploratory research discussion and practical feedback. Judge reason: The sender details identify "Demo Researcher" and "University research team," and the research context asks for source-supported introductions and two draft emails, but it does not explicitly say the message asks for an exploratory discussion and practical feedback.
- Extracted statement: The message asks whether the documented activity could be relevant to the research. Judge reason: The context includes a request for an instrumentation company that could discuss which measurements are feasible, but it does not explicitly mention asking whether the documented activity could be relevant to the research.

The judge is Mini; Strong performs selection and originally labelled sources. Neither is human ground truth. One draw per implementation cannot separate stochastic variability from a policy change. Four source-informed consumed requests cannot establish generalisation, statistical superiority, real availability, correct PI identity, email deliverability, willingness, customer demand or market validation. A grounded but irrelevant recommendation can score high on faithfulness; appropriate abstention reduces metric coverage and must be interpreted with the task checks.

Estimated cumulative new cost: **$0.786020**, within the **$2** cap, including both fresh arms, drafts, RAGAS judges and relevance embeddings. Token-rate estimate, not an invoice. Offline audit checked 144 request/usage records, reconstructed 36 RAGAS values and 8 task-check outcomes. No email client or real sending; no staging or commits. Historical final scores and the evaluated submission ZIP remain unchanged.

Reproduce the saved arithmetic/provenance audit without API calls: `python3 scripts/report_branch_pilot.py`. Inputs, protocol, frozen code hashes and compressed raw evidence are in `data/branch_pilot/`; full individual metric values are in `reports/branch_pilot.json`.
