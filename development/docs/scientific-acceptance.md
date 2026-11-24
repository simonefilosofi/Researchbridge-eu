# Five-case scientific-agent acceptance check

## Decision

The scientific agent now passes all five automated case checks after two small control fixes. Assistant review gives two cases an unqualified pass and flags qualifications in three. This is technical/regression progress, not full product acceptance. Independent teammate review and broader quality evaluation remain pending.

## Frozen scenarios

Before calling the agent, inspect the complete source objectives and freeze five explicit task/need profiles, expected seed projects, documented academic participants, relationship types and forbidden claims. Keep the existing semantic pilot and date fixed (`2026-11-16`); no corpus or embedding changes were made.

| Case | Topic | Expected project | Relationship | Academic participant |
|---|---|---|---|---|
| A01 | Few-label 3D forest mapping | 101210701, DeepForMaP | Similarity | Université Bretagne Sud, France |
| A02 | Embedded heat-pump monitoring | 101147440, Smart-Pumps | Complementarity | Hellenic Mediterranean University, Greece |
| A03 | Geothermal flow/deformation modelling | 101002507, MaPSI | Complementarity | University of Bergen, Norway |
| A04 | Insurance archives and climate-history research | 101231057, Fair-Weather Finance | Similarity | University of Zurich, Switzerland |
| A05 | Open-science/IP research practices | 101188026, IP4OS | Complementarity | Kiel University and other documented participants |

These profiles were written by the implementation assistant from known corpus sources. They are synthetic, source-enriched cases, not independent researcher requests or exhaustive relevance judgments. Some projects appeared in the separate embedding-adapter experiment; that adapter remains disabled. This is not a representative European discovery benchmark.

## Initial run and fixes

The unchanged agent initially passed all automated checks in three of five cases:

- A01 returned the correct project but labelled a request for comparable work as complementarity.
- A04 read the expected project, then requested the same source again and stopped under the duplicate-action guard.

The initial report is retained. Two fixes were made:

1. Only an unambiguous **leading explicit intent** in the supplied need (for example “Comparable…” or “Complementary…”) constrains the output relationship before generation. The constraint is derived from the actual input text, never from expected labels. Mixed intent and requests without that clear prefix retain model interpretation. This is not a general natural-language or negation parser; an explicit intent choice remains preferable in a future interface. A valid label does not prove the proposed connection is useful.
2. Planning receives the full retained objective after reading it. A repeated read of an already retained source finalises from that original evidence without another tool call. Repeated identical searches still stop. Budgets and source-ID permissions remain enforced.

The same cases were rerun. They therefore became development/regression cases; the final score is not held-out generalisation evidence. The model, corpus, embeddings, profiles and expected labels were unchanged.

## Final automated results

All five cases:

- complete with recommendations;
- return their predeclared expected project;
- use the requested relationship label;
- include the documented academic participant;
- preserve the user’s stated scientific task.

Every final trace searches once, reads once and finishes, with four generation calls and two evidence-tool calls. Query embeddings are additional provider calls. These examples do not demonstrate a benefit from adaptive planning over a fixed pipeline.

## Content review

The implementation assistant reviewed full original objectives, selected quotes, generated rationales, proposed partner contributions, joint next steps and unknowns. Independent expert/human review is still pending.

| Case | Review | Remaining issue |
|---|---|---|
| A01 | Qualified | Full source supports named learning methods, but the selected quotations do not cover all those details. |
| A02 | Pass | Sensible requirements discussion; low-power details and access remain unknown. |
| A03 | Qualified | Proposed calibration should first confirm that experimental measurements and boundary-condition data exist. |
| A04 | Pass | Relevant historical research and archival-method discussion; archive access remains unknown. |
| A05 | Qualified | Check framework availability before proposing to use it for software-workflow mapping. |

No claim of actual willingness, guaranteed external resource access, legal clearance or market validation is established. Source-stated plans remain separate from delivered outputs. The detailed grades and notes are in the final JSON report. These are qualitative assistant judgments, not a calibrated model-quality score.

## Cost and execution

The initial run plus additional exact requests after the fixes cost approximately **$0.01269** at public list prices, including query embeddings. Unchanged response captures were reused without another provider call. Existing document vectors were reused.

Actual OpenAI calls used the permitted curl transport; exact captured responses were processed by the production agent with real local search/read tools. This was not an uninterrupted live Python HTTP run. Replay processing time excludes network time; no latency comparison is claimed. Auth configuration was removed; public request/reply captures remain under ignored runtime storage.

All **37 unit/control tests pass**, including the two new intent and repeated-read regression checks.

## Reproduce and review

```sh
python3 scripts/evaluate_scientific_acceptance.py
python3 -m unittest discover -s tests -v
```

The evaluator makes paid calls. Its default output is `runtime/scientific_acceptance_run.json`, preserving the tracked reviewed experiment. It returns a nonzero exit code for technically incomplete investigations; inspect automated and semantic checks separately.

Files:

- `data/evaluation/scientific_acceptance_cases.json`: frozen profiles, source-derived expectations and rubric.
- `scripts/evaluate_scientific_acceptance.py`: repeatable runner and automated checks.
- `reports/scientific_acceptance_initial.json`: initial failures before fixes.
- `reports/scientific_acceptance.json`: final raw outputs, assistant review, checksums and decision.
- `reports/scientific_acceptance_api_usage.json`: actual usage and estimated cost.
- `runtime/scientific_acceptance_api_replay/`: local public payloads/replies, excluded from Git.

Next, have a teammate review relevance, factual support and practical usefulness without treating expected IDs as the only valid answers. Tighten citation coverage and availability prerequisites in the outstanding proposals. Industry evidence collection and an independently scoped industry investigator can proceed next; L4 superiority claims and full product acceptance require the remaining quality gates.
