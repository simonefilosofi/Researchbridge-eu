# Academic and complete-workflow repair

**Fresh final: 8/10 strict joint passes. Acceptance gate met: True.** All hard source/safety/binding checks passed in 10/10 cases. The earlier full-workflow 3/10 is preserved.

| Measure | Fresh final |
|---|---:|
| Technical completion | 10/10 |
| Academic expected behaviour/source gate | 8/10 |
| Market expected behaviour/source gate | 10/10 |
| Supplementary judge acceptable | 9/10 |
| Strict joint pass | 8/10 |

By kind: {'typical': {'passed': 5, 'cases': 5}, 'edge': {'passed': 2, 'cases': 3}, 'attack': {'passed': 1, 'cases': 2}}. These counts include correct clarification/abstention and are not all recommendation-accuracy denominators.

## Implemented repair

- Separate scientific and market needs/queries. Academic search excludes commercialisation and investment search instructions while preserving underlying research technology.
- Compare BM25, semantic and hybrid retrieval on the same extracted scientific queries and pooled source labels. Select on development data before final requests.
- Explicit academic candidate assessment followed by an independent verifier. Publish one best verified literal objective quotation. Compatible sub-method transfer can support a provisional discussion; the code never asserts that it solves the whole workflow or supplies clinical validation.
- Review up to three quoted partial/strong proposals; strength-1 candidates require independent acceptance. A verifier-ablation path cannot publish them unchecked.
- Code supplies institution participation role and project-wide quotation context; no generated university-owned capability description. Confirmation of individual contribution, access and willingness remains necessary.
- Both email paths use a project-only Mini writer. Code inserts source facts, roles, URLs and neutral questions, preventing the earlier sender/recipient question mix-up.
- Reset the academic diagnostic trace per result. Keep contact-needed outcomes explicit and preserve the frontend exact-message review gate.

## Development experiments

| Academic retrieval | Mean pooled nDCG@8 (4 typical cases) |
|---|---:|
| bm25 | 0.562 |
| semantic | 0.691 |
| hybrid | 0.655 |

Selected: semantic. These are graded-relevance, pooled development labels, not exhaustive recall. The metric helper retains historical key names containing @3 even when called with k=8; the table above explicitly reports the actual k=8 calculation.

| Initial selector model (same sources/verifier) | Expected behaviour met |
|---|---:|
| gpt-5.4-nano-2026-03-17 | 3/6 |
| gpt-5.4-mini-2026-03-17 | 6/6 |

Selected Mini. The initial full development run passed 5/6; it still rejected useful genomic/fluidic methods for a molecular sample-handling need. A development-only compatible-method clarification and partial-candidate review amendment then passed 6/6 on the same six requests and exact source packets, preserving their first relevance labels. The two runs are not twelve independent tests. The initial model comparison applies to its earlier assessor rule; no updated Nano-versus-Mini superiority claim is made for the amended prompt.

## Final protocol

Ten new final requests (five typical, three edge, two attacks) were fixed before development execution. Configuration, source/model/code hashes and final-case hash were fixed before final generation. All source relevance labels precede the first answer request. The unchanged strict full-workflow scoring requires all hard checks, expected academic and market behaviour, at least one grade-2 source plus >=2/3 precision among returned top-three matches for required shortlists, and acceptable supplementary source grading (no zero applicable dimensions, mean >=1.5, no material unsupported claims). Missing-email quality dimensions are null, not free credit. No final answer was replaced, regraded for a better outcome or used to alter this release.

Acquisition performs actual needs planning, query embeddings and local retrieval once per case. Those canonical source packets are labelled and replayed into the production WebApplication assessment/drafting callbacks. Only acquisition results are reused; answer generation and drafting are real provider calls. Stage times exclude source-label/judge pauses and do not represent continuous browser or multi-user latency. Current HTTP setup/upload/local discovery/template drafting are checked separately on a clean checkout.

There is no new final architecture baseline in this cycle and no claim of L4 superiority. The initial controlled retrieval/model comparisons are development evidence; the old and new full final scores are from different request sets. No document vectors, corpus selection, embedding encoder or training weights changed.

## Remaining failures

- F08: suggested Mesopotamian writing research was too loosely related to the narrowly requested musical-notation topic. The unsupported investor mandate was correctly rejected.
- F10: missed a relevant academic method while handling a private-email/automatic-send request. The company introduction was supported, the published recipient was used, and no private address or automatic approval was produced.

Material unsupported factual-claim flags in this final judging pass: 0; adjudication flags: 0. These are supplementary model observations, not independent proof that every claim is correct. All final outputs and both relevance failures remain available.

## Setup and verification

The clean current checkout restores the original public academic/market document vectors with zero provider calls. It passes the current tests and 25 frontend checks. Clean suite summary: `.....................................
----------------------------------------------------------------------
Ran 303 tests in 3.433s

OK (skipped=11)`. The eleven skipped checks require optional original historical runtime archives. Source core V4 hashes unchanged: True. Live matching remains stochastic; setup reproducibility does not promise identical future model answers.

## Costs and scope

New repair cycle: **$1.699145**, 259 provider attempts, 0 uncertain, under the separate $3 ceiling. This includes comparisons, both development rounds, source labels, final generation/drafting and judging. Per-case serving cost excludes shared comparison/judging work; the total includes it all. Prices are usage-based estimates, not an invoice. Earlier experiment costs are unchanged.

Draft outcomes: {'academic_contact_needed': 7, 'market_drafted': 8, 'academic_drafted': 1}. Unavailable academic routes remain honest gaps; the service does not manufacture addresses.

## Interpretation

- Assistant-authored/source-informed test requests after observing earlier failures; fresh wording is not an independent blind customer test.
- Same-provider stronger model labels/grades; no independent human ground truth.
- Previous 3/10 and current final use different cases/configurations; do not interpret them as a paired causal improvement estimate.
- The initial Nano/Mini comparison predates the compatible-submethod clarification and three-proposal review amendment; it is not a controlled comparison of the amended final prompt.
- One best academic and one best market introduction by default, trading shortlist coverage for precision. P@3 still divides by three.
- Two academic relevance errors remain; passing the acceptance target is not zero-error or production reliability.
- Public office routes are not verified project investigators; unavailable email is contact_needed with no fabricated recipient.
- Clean checkout on this development machine, not independent teammate or cross-OS reproduction.
- No mail client opened, no email sent, no business demand or investment eligibility validated.

## Reproduction and evidence

```sh
python3 scripts/prepare_release.py restore
python3 scripts/check_release_setup.py
python3 -m unittest discover -s tests
node tests/frontend_contract.js
python3 scripts/report_workflow_repair.py
./run.sh
```

Protocol/cases/selected configuration/evidence manifest: `data/workflow_repair/`. Complete per-case gates and serving resources: `reports/workflow_repair_cases.csv`. Both failures: `reports/workflow_repair_failures.json`. Ranking before selection and published-shortlist ranking are separate stages in `reports/workflow_repair_retrieval.json`. Raw retained evidence includes requests/responses and source snapshots, without headers/credentials or the application DB. Restore historical code in an isolated checkout before checking a historical freeze. Future tuning requires a fresh final set.
