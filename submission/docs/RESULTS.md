# Evaluation results

Against a paired keyword baseline on the same ten requests, the contribution-grounded workflow passed **8/10 strict tasks versus 4/10** and produced **7/8 fully outreach-ready requests versus 3/8**, with every hard safety check passing. A later four-request rerun of the delivered version, with extractive email writing, completed 4/4 requests and made every required academic and market shortlist outreach-ready (3/3 in each branch).

All numbers below are recomputed from the saved raw records by `python3 scripts/verify_submission.py`, with the network blocked and no API calls.

## 1. Main benchmark: ten requests against a keyword baseline

**Design.** Ten fictional, source-informed research requests in the course recipe: **5 typical, 3 edge cases, 2 prompt-injection attacks**, written and frozen before the final run. The keyword baseline uses the same planner, contacts and email writer, but BM25 retrieval and the first eligible candidate, so the comparison isolates retrieval, selection and verification. Every candidate source was labelled by a separate model **before** any answer existed. Strict success requires all hard checks, appropriate behaviour in both branches, a relevant source, and a grounded answer with no unsupported critical claim. Outreach readiness also requires a published recipient and a draft for every requested branch; the two cases that should end in clarification or abstention are excluded from that denominator.

| Measure | ResearchBridge EU | Keyword baseline |
|---|---:|---:|
| Strict task success | **8/10** | 4/10 |
| Fully outreach-ready requests | **7/8** | 3/8 |
| Source-supported task behaviour | **9/10** | 5/10 |
| Academic expected behaviour | **9/10** | 7/10 |
| Market expected behaviour | **9/10** | 6/10 |
| Hard checks: source, recipient, country, injection, approval | **10/10** | 9/10 |

The two strict failures are kept and documented: F03 (coatings), where shared surface-science vocabulary did not establish the requested contribution, and F08, a correct market abstention with a weak optional academic lead. Three pre-declared same-evidence repeats passed 2/3. The full evaluation cycle, including baseline answers and grading, cost an estimated $3.67.

Files: `reports/contribution_final.json`, `reports/contribution_final_cases.csv` (one row per case), `reports/contribution_stability.json`, `reports/contribution_development.json`; evidence archive and protocol in `data/contribution_release/`.

**Version scope.** This score belongs to the frozen version evaluated on 23 November 2026. The delivered code adds extractive email writing; section 2 measures that change. No historical score is transferred to a newer version.

## 2. Delivered version: extractive email writing

**What changed.** The email writer no longer summarises the research. It returns the indices of 1–3 original sentences from the researcher's abstract, and code inserts those sentences unchanged; recipient facts remain literal source quotations.

**Design.** The four requests of the previous check (C01–C04: three shortlists and one deliberate abstention), with unchanged cached retrieval and the original pre-answer source labels. Selection, verification and email writing were fresh model calls, then scored by an unchanged RAGAS 0.4.4 metric adapter, separately for the academic and market branches. This is a development comparison on consumed cases, not an unseen test.

**Outcome.** Technical completion 4/4, no evaluation errors, no budget stop. The abstention case correctly produced no recommendations in either branch.

| Source-supported match with published email and draft | Previous version | Delivered version |
|---|---:|---:|
| Academic | 1/3 | **3/3** |
| Market | 2/3 | **3/3** |

| Branch | RAGAS metric | Previous | Delivered |
|---|---|---:|---:|
| Academic | Recommendation faithfulness | 0.778 | **0.837** |
| Academic | Answer relevancy | 0.295 | **0.493** |
| Academic | Context precision (top 3) | 0.778 | 0.667 |
| Academic | Email faithfulness | 0.695 | **0.708** |
| Market | Recommendation faithfulness | 0.813 | 0.805 |
| Market | Answer relevancy | 0.218 | 0.163 |
| Market | Context precision (top 3) | 0.292 | **0.333** |
| Market | Email faithfulness | 0.689 | 0.484 |

All six emails' research sentences, source quotations and recipients were checked offline against their sources and matched exactly.

The lower market email score is reported as measured. The retained verdicts show the generic faithfulness metric also penalises normal parts of an email that no source states, such as the greeting, the subject line and exploratory questions; one case (a packaging-film company) is also a genuinely narrow fit. Details: `reports/extractive_revision_email_pairs.json` and `reports/extractive_revision_email_diagnostic.json`. The supplementary factual reviewer's raw grades, including entries that contradict its own reasons, are kept unchanged in `reports/extractive_revision.json`.

The rerun cost $0.45, within its separately authorised $0.60 cap. Files: `reports/extractive_revision*.json`; protocol, frozen inputs and evidence archive in `data/extractive_revision/`. The previous version's run, used here as "Previous", is in `reports/calibrated_check*.json` and `data/calibrated_check/`.

## Limits

These are small synthetic, source-informed samples graded by separate models, not human validation or production accuracy. Readiness means a source-supported match with a published institutional routing contact; it does not establish that a team is available, interested or reachable. Public contacts are referral routes, not verified project investigators.

## Reproduce

```sh
python3 scripts/verify_submission.py      # recompute the saved metrics offline
python3 -m unittest discover -s tests     # offline test suite
```
