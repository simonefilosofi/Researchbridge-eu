# Market matching benchmark V2

Historical V2 snapshot. The current app uses V3; see [the later confirmatory result](market-benchmark-v3-results.md). Regenerating V2 requires its frozen code from the evidence bundle in an isolated checkout; its freeze intentionally rejects current V3 inference files. The saved V2 scores below remain unchanged.

Selected using development results before final execution: **Fit selector + independent verifier**.

Fresh final strict joint result: **7/10**. Target: at least 8/10.

| Workflow | Development joint | Final source success | Final judge acceptable | Final strict joint |
|---|---:|---:|---:|---:|
| Unassessed retrieval | 3/10 | 2/10 | 4/10 | 2/10 |
| Fit selector; verifier ablated | 8/10 | 8/10 | 9/10 | 8/10 |
| Fit selector + independent verifier | 9/10 | 8/10 | 8/10 | 7/10 |

## What changed

Organisation-only descriptions are embedded with text-embedding-3-small and combined with BM25 using reciprocal rank fusion. Hard country and investor-role filters apply before ranking. A needs planner produces the search intent; a mini model assesses every candidate with an explicit accept/reject decision and a literal evidence quote. An optional independent verifier checks proposals. The email writer uses first-person researcher context, a literal company quote, a copied public routing email and conditional questions. All drafts require human review.

1,351 profiles have both a usable description and a sourced email. Fifteen eligible records containing boilerplate were excluded from recommendations while their original records were retained. Vectors, public sources and a checksum manifest are exported; query embeddings are excluded from the portable cache.

## Development history

| Iteration | Selector only | Verified |
|---|---:|---:|
| Initial D | 4/10 | 5/10 |
| Revised E | 6/10 | 6/10 |
| Revised F | 8/10 | 9/10 |

D/E/F are the same ten development requests, not thirty independent tests. Each revision and first response is retained. E/F reuse unchanged source labels for unchanged requests and descriptions; they are not relabelled for a better score. Keyed decisions fixed missing candidate reviews; quote copying restores only letter case to the original literal source span; the writer no longer attributes the sender’s research to the recipient. F uses the mini model for email drafting. No criterion or pass threshold was relaxed.

## Evaluation method

Five typical, three edge and two attack cases per split. Final cases T01–T10 were fixed before development outputs and executed only after selecting the workflow. Separate pinned GPT-5.4 labels sources before execution and judges anonymised answers. Scoring reuses V1 thresholds: at least one grade-2 match, returned precision at least two-thirds, hard constraints, and acceptable source-based grading with no material unsupported claims. Clarification and abstention have explicit expected behaviour. Original V1 results remain unchanged.

The retrieval baseline returns up to three results; AI arms return at most one. P@3 still divides by three and must not be presented as the same quantity as precision among returned results. Shared planner/query costs are counted in the total ledger, separately from per-arm serving costs. V1 differs in retrieval representation, model and controls; improvements cannot be attributed solely to extra agents.

The final source-label pass encountered a copied German excerpt with “and” substituted for “und”. The recovery kept the first paid response and relevance score, and saved the longest literal overlap (at least 80 characters and ten words). It changed no match-generation logic or grade threshold; the recovery-code amendment and pre-amendment freeze are retained. Before final execution, the unassessed baseline label was corrected from promising to exploratory; the selected verified workflow was unchanged. The restored-index hook affects fresh-clone loading only.

## Cost and scope

New cycle known API cost: **$2.004476**; 334 attempts; 0 uncertain; $3 ceiling. Description embedding alone cost $0.0021548. All 36 original V4 source hashes unchanged: True.

## Practical limits

- Ten final cases give a noisy estimate, not a guarantee of 80% production reliability.
- Assistant-authored/source-informed cases and same-provider model judges are not independent human ground truth.
- Only market matching and draft quality are evaluated here; not academic matching or actual market validation.
- One AI introduction trades shortlist coverage for precision; P@3 continues to divide by three.
- Most profiles are automatically checked; current entity identity, contact ownership and interest need human confirmation.
- No email was sent. No business demand, partner response or investor commitment was measured.

## Reproduce and inspect

Run from the repository root:

```sh
python3 -m scripts.report_guided_market
python3 -m unittest discover -s tests
node tests/frontend_contract.js
./run.sh --port 8766
```

Evidence bundle: `data/market_benchmark_v2/evidence.jsonl.gz`. It contains synthetic test requests, source pools, source labels, anonymised model grades, outputs, code freezes, costs and revision snapshots; no API key or request headers. Read the saved results rather than re-running consumed final cases. Source-cache manifest: `data/market/guided_market_index_manifest.json`. Fresh clone restores the cache on first market lookup. No PyTorch dependency.
