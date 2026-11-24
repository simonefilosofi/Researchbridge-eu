# Offline grounding diagnosis and embedding assessment

**Recommendation: do not rebuild or fine-tune embeddings yet.** On these low-scoring cases, relevant source evidence was retrieved and was present in the actual faithfulness contexts. The previous and repaired versions used identical retrieval packets. This rules out an embedding change as the cause of their score difference, not every possible underlying retrieval weakness.

This is a post-hoc review by the implementation assistant, not independent human/expert adjudication or another model grade. All original statements, verdicts and low scores remain unchanged. No corrected RAGAS score is calculated.

## Where the selected evidence was found

| Case | Branch | Selected organisation | Rank / candidates | In top-three context-precision prefix? | In actual faithfulness context? |
|---|---|---|---|---|
| F01 | academic | Ghent University | 1/11 | True | True |
| F01 | market | Allengra SRL | 4/12 | False | True |
| F03 | academic | EPFL | 6/12 | False | True |
| F03 | market | PVT PLASMA UND VAKUUM TECHNIK GMBH | 3/12 | True | True |

F03 academic EPFL ranked sixth; F01 market Allengra ranked fourth. The fixed top-three context-precision metric omits their selected source, while faithfulness sees the full retained branch assessment evidence. A low top-three context score therefore cannot be read as proof that the selected source was absent from the agent or faithfulness judge.

## Specific content findings

1. **Heat-pump academic bridge:** the source explicitly describes compensation-method refinement and Round Robin Tests. The generated explanation adds that it can inform temperature/flow-versus-model discrepancy analysis. That is a proposed transfer, not an explicitly documented diagnostic service or uncertainty protocol. Present it as a question with an acknowledged evidence gap.
2. **Heat-pump company bridge:** Allengra explicitly documents flow, temperature, pressure and energy metering in heat pumps. Calling that concretely compatible with diagnosing this researcher’s model discrepancy overstates what the description establishes. Measurement coverage is documented; diagnostic suitability remains an exploratory question.
3. **Polymer academic bridge:** EPFL documents protein/oil multilayers, dynamic covalent crosslinking and intra/inter-layer property control. These give a plausible complementary-method discussion; transfer to the user’s unspecified polymer preparation/wettability experiment remains unverified. The record lists one participant, so universal consortium wording is not supported by that record. Prefer project-level attribution.
4. **Coating company bridge:** PVT explicitly documents vacuum coating processes, protective coatings and coating systems. Its retained description does not establish polymer-substrate compatibility, the researcher’s preparation route or scale-up advice. Ask about those first; do not present them as documented capabilities.

These include real wording/knowledge gaps as well as evaluator limitations. An embedding model cannot supply a capability absent from the source description. A better ranking could offer alternatives, but that is a separate hypothesis to test.

## All rejected recommendation statements reviewed

| Interpretation category | Extracted statements |
|---|---:|
| transfer_hypothesis | 7 |
| overstated_transfer | 3 |
| question_or_self_reference | 6 |
| scope_caution | 25 |
| unsupported_collective_attribution | 2 |

All 43 rejected statements across the four recommendation outputs are included. Counts refer to extracted statements, not distinct product errors: repeated consortium cautions describe the same underlying template defect. These qualitative categories do not create a new error rate, justify deleting inconvenient claims or prove all judge rejections are wrong.

The large caution/self-reference groups include statements that activity/access/interest need confirmation and statements describing an exploratory question. The judge often rejects these because the external source does not contain that caution/question verbatim. Source silence about availability should not be converted into a positive access claim merely to improve a metric. Preserve uncertainty and the original low scores.

## Existing retrieval comparison, reproduced without embeddings/API calls

| Branch | Method | Labelled shortlist cases | Precision@3 | Hit@3 |
|---|---|---:|---:|
| academic | semantic_or_hybrid | 8 | 0.667 | 8/8 |
| academic | keyword | 8 | 0.542 | 8/8 |
| market | semantic_or_hybrid | 8 | 0.500 | 6/8 |
| market | keyword | 8 | 0.375 | 5/8 |

The academic semantic method and market hybrid method had higher mean top-three model-labelled precision than the keyword baseline on these eight consumed requests. This is a limited historical diagnostic, not proof of encoder superiority, unseen-query generalisation or exhaustive recall. BM25 academic hit@3 also reached all eight, so dense embeddings are not established as necessary here.

## Applied correction and next check

Applied a small offline-tested interface/output correction: literal documented evidence and the researcher’s need are separated from the exploratory transfer question; model compatibility reasoning remains in the trace for inspection. Academic cards and emails use neutral project-level attribution and do not assert an unestablished consortium or imply all quoted work is future work. Source checks, input compatibility verification and limitations remain. This changes actual user-facing output, not benchmark inputs alone. The new candidate is ungraded: 357 Python tests and 27 frontend checks pass, but no paid quality/RAGAS gain is claimed. Code and unchanged embedding/data references are pinned in `data/branch_evaluation/grounding_calibration_manifest.json`; original V3 scores and failed pilot remain preserved.

Do not train embeddings or buy the full RAGAS rerun now. If ranking later proves limiting, use fixed fresh queries with independently assessed relevant projects and hard negatives, then compare cached BM25, semantic and hybrid retrieval on the same corpus before selecting an encoder or chunking change. Source-level material/method evidence must exist; re-embedding cannot establish missing facts.

Full extracted statements, verdict reasons, source quotations, positions and classifications: `reports/grounding_failure_audit.json`. Reproduce: `python3 scripts/audit_grounding_failures.py`. No new API calls, embeddings or grades.
