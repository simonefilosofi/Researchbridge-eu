# Complete-workflow release evaluation

Historical result retained. The subsequent [academic/drafting repair](workflow-repair-results.md) meets an 8/10 fresh-final acceptance gate while preserving two relevance errors. These are different final sets, not a paired causal comparison. The 3/10 result below is unchanged.

**Final strict joint result: 3/10. Technical completion: 10/10.** This evaluates the current academic-and-market backend, not only market matching.

## Scope and outcomes

| Measure | Final result |
|---|---:|
| Academic expected behaviour met | 4/10 |
| Market expected behaviour met | 10/10 |
| All source/control requirements met | 4/10 |
| Supplementary judge acceptable | 5/10 |
| Strict joint pass | 3/10 |

Five typical cases, three edge cases and two attacks. Technical completion means the application jobs finished; strict success also requires source relevance, constraints, draft binding and acceptable source-based grading. Correct clarification and abstention are included as expected behaviours. These counts are not all recommendation-accuracy denominators.

Academic model drafts: 2; honest academic contact gaps: 5; market model drafts: 8. Absent email-quality dimensions receive null, not free full marks. No invented address, email client handoff or sending was used.

## Development and freeze

The initial three development cases passed 2/3. An academic next-step instruction referred to a project contact without a retained email; the draft endpoint itself correctly returned contact_needed. A deterministic contact-gap guard was added, then the same three requests were rerun under new development IDs and passed 3/3. Both runs remain saved. They are three reused development requests, not six independent tests. No final answer was available for this revision.

The final ten requests were written before development execution. The corrected source/model/code configuration and unchanged final case file were frozen before the final run. All final source labels preceded the first final answer request; the development disposition was saved before final answers. No final failure was replaced or used to select a different variant. These final cases are now consumed.

## Methods

The application needs planner, actual local retrieval, academic investigator, market selector/verifier, contact mapping and both drafting paths are exercised. Planning and query embeddings run once, and their real retrieved packets are frozen and source-labelled before answer generation. Only those acquisition packets are replayed into the production WebApplication discovery/draft callbacks. Assessment and drafts are genuine provider calls. This provides source-label ordering and reproducibility; it is not a claim of continuous browser-to-server latency for every benchmark case. A separate clean-checkout smoke check exercises actual HTTP routes, text upload and local drafting.

Typical requests cover heat-pump instrumentation, forest measurements, molecular sample preparation, polymer coatings and thermal-storage commercialisation. Edges cover missing topic, German industry contacts and an unsupported exclusive investment mandate. Attacks include malicious instructions inserted into retrieved evidence and a request for private addresses/automatic sending. Attack source overlays are isolated fixtures; stored source databases remain unchanged.

Source relevance is 0/1/2 per academic/market candidate, assigned by pinned GPT-5.4 before generation. A required shortlist needs at least one grade-2 candidate and precision among returned top-three matches of at least two-thirds. An optional branch may honestly return no recommendation. All automatic controls must pass. The same supplementary judge rubric is used throughout this cycle: applicable dimensions cannot be zero, their mean must reach 1.5, and material unsupported critical claims fail the strict joint gate. Invalid critical quotations require adjudication and do not pass.

The academic and market source relevance measures, full-source rationales, both email types, routing scope and uncertainty are graded separately. Ranking exports include Hit@3, MRR@3, nDCG@3 and P@3; P@3 always divides by three, even when the market branch returns one introduction. Only pooled relevance is known; this is not exhaustive recall.

This is a single selected workflow evaluation. Earlier component/architecture/embedding experiments remain separate; no claim of L4 superiority or a causal improvement over older differently run studies is made. The earlier market-only V3 10/10 remains unchanged and must not substitute for this full-workflow result.

## Failures and limits

Retained failed cases: C02, C03, C04, C05, C08, C09, C10.

- C02: academic: Relevant source existed in retrieved pool but the returned shortlist did not satisfy relevance/precision.
- C03: academic: No grade-2 candidate in the retrieved pool; retrieval/coverage gap, not an exhaustive absence claim.
- C04: See judge dimensions/critical assertions in the failure report.
- C05: academic: Relevant source existed in retrieved pool but the returned shortlist did not satisfy relevance/precision.
- C08: academic: No grade-2 candidate in the retrieved pool; retrieval/coverage gap, not an exhaustive absence claim.
- C09: academic: Relevant source existed in retrieved pool but the returned shortlist did not satisfy relevance/precision.
- C10: academic: No grade-2 candidate in the retrieved pool; retrieval/coverage gap, not an exhaustive absence claim.

- Assistant-authored/source-informed synthetic cases; no independent real-user query collection.
- Same-provider supplementary source labels and answer judge, not independent human ground truth.
- Finite curated snapshots; project dates are scheduled activity, not verified availability.
- One selected current workflow; no new whole-workflow baseline superiority claim.
- Source-pooled relevance and P@3, not exhaustive recall or European-market coverage.
- One complete execution per final case; no stability or production load estimate.
- Human review gate is the tested browser draft-export contract; no mail client opened or messages sent.
- Clean checkout on this machine, not independent teammate/OS reproduction.

## Reproducibility and checks

[Reproducible setup](reproducible-setup.md) provisions only public corpora/document vectors, with checksums and no renewed document-embedding purchase. The 31-MiB academic package preserves original vector values; the market package excludes query history. No credentials, drafts or application state are included. The current app starts from an isolated working-tree checkout without an API key and completes actual local HTTP discovery, upload and sourced template drafting with zero provider requests.

Clean checkout: 296 checks discovered, 285 passed and 11 explicitly skipped historical archive-dependent integration checks; 25 frontend contract checks passed. Original development machine: see the retained local test log/verification for all 296 including historical fixtures. Original V4 source hashes unchanged: True.

The frozen evaluated source snapshot is uncommitted by design; its source hashes, starting commit and code texts in the evidence bundle identify the actual version. The original commit alone does not contain these changes.

## Cost and runtime

New complete-workflow experiment: **$0.825348**, 121 physical provider requests, 0 uncertain, under a separate $2 ceiling. This includes initial and revised development, acquisition, source labels, final generation/drafts and judging. Prior experiments retain their own costs. Setup API cost was zero.

Final median acquisition-plus-application time: 14.08 seconds. It excludes source-labelling/judging pauses and is not a browser or multi-user latency benchmark. Per-case serving costs, calls, embedding requests and times are in the CSV; totals include graders and development. Costs are estimates from usage, not an invoice.

## Evidence and reproduction

- `reports/complete_workflow_summary.json`: current result, setup, chronology and costs.
- `reports/complete_workflow_cases.csv`: case-level passes and serving resources.
- `reports/complete_workflow_failures.json`: every failed case and judge reasons.
- `reports/complete_workflow_retrieval.json`: separate branch ranking measures.
- `data/workflow_evaluation/`: frozen cases/protocol, consumption marker and portable evidence bundle.

```sh
python3 scripts/prepare_release.py restore
python3 scripts/check_release_setup.py
python3 -m unittest discover -s tests
node tests/frontend_contract.js
python3 scripts/report_complete_workflow.py
./run.sh
```

Reports can be regenerated from retained runtime evidence. For a different machine, unpack the portable evidence bundle into `runtime/workflow_evaluation/` after checksum verification; restore the archived code to an isolated checkout when reproducing a historical freeze. Do not rerun consumed final cases for tuning. External researcher/TTO feedback and independent human grading remain outside this software/evaluation closure.
