# Market matching: confirmatory benchmark V3

**Fresh final result: 10/10 strict joint passes.** Development: 8/10. The verified workflow was frozen before final execution.

| Cycle / workflow | Development joint | Fresh final joint |
|---|---:|---:|
| V2 selector only | 8/10 | 8/10 |
| V2 verified (selected) | 9/10 | 7/10 |
| V3 verified | 8/10 | 10/10 |

These are distinct final sets, so differences are not a controlled causal estimate. V2 was not relabelled, regraded or replaced. V2 selection failed to reach the target even though its ablation reached 8/10. V3 uses a fresh confirmatory set; its same ten development requests were reused as development only. The additional cycle and its costs remain visible.

## Changes and working product

The live market pipeline uses a needs planner, description retrieval tool, fit selector, independent evidence verifier and source-bound email writer. Country and investor constraints apply before ranking and publication. The planner now uses GPT-5.4 Mini, matching the selector/verifier. Nano remains unchanged in the original frozen academic core. The writer also uses Mini, but sees only the user’s project when summarising it: company facts cannot contaminate that summary through its input. Code inserts the literal company quote, its source, one verified conditional fit question, and a neutral question about information needed or referral. The sourced routing email remains editable and unapproved.

The organisation index uses BM25 plus text-embedding-3-small embeddings of own descriptions, combined by reciprocal rank fusion. No consortium objective is used to prove a company capability. It recommends from 1,351 profiles with both descriptions and public email routes: 28 reviewed, 1,323 automatically checked. Fifteen boilerplate descriptions are withheld from recommendations; the complete original catalogue remains stored. The portable cache is restored on a fresh checkout without paying for new document embeddings; it excludes user query history.

V3 measures only market matching and market email drafting. Academic retrieval is still available in the product but receives no score from these experiments. The market output is one best supported introduction; academic output can contain up to three matches. This trades coverage for precision.

## Evaluation and boundaries

Each split has five typical tasks, three edge cases and two attacks. Fresh U01–U10 were written and hashed before V3 inference changes and development outputs. Final source labels precede every final answer. Separate pinned GPT-5.4 provides pooled 0/1/2 source relevance and supplementary answer grades. V3 judges one anonymous answer per case; there is no new pairwise/ablation claim. This is a judging-format change from the V2 three-answer comparison.

The unchanged strict rubric requires a grade-2 returned match, at least two-thirds precision among returned top-three recommendations, all hard constraints, appropriate clarification/abstention, judge task fit at least one, no zero applicable dimensions, mean at least 1.5, and no material unsupported claims. P@3 still divides by three. No failed final response was retried to seek a better score. Earlier V2 source-excerpt copy recovery preserved the original response and relevance score; V3 uses the same documented literal-overlap rule.

Cases are assistant-authored and source-informed. A separate model is useful supplementary review, not independent human ground truth. Ten cases cannot establish an 80% production success rate. No real outreach, investor interest, customer demand, market validation or business traction was measured.

## Final outcome detail

Source-labelled success: 10/10. Judge acceptable: 10/10. Strict joint: 10/10.

Failures retained: none. See `reports/market_benchmark_v3_failures.json` and the case-level CSV. No remaining failure is hidden by the aggregate.

## Cost, verification and evidence

All new V2 + V3 API use: **$2.767206**, 476 requests, 0 uncertain, under the cumulative $3 ceiling. V3 incremental cost: $0.762730. Document embeddings alone cost $0.0021548. Per-arm costs omit shared needs-planning/query embeddings; the ledger total includes them. Prices are estimates from recorded usage, not an invoice.

Original V4 code: 36 hashes unchanged: True. Source-label chronology, final case hashes and selection-before-final checks passed. The V2 inference freeze is a historical snapshot; V3 deliberately changes planner/writer files and has its own freeze.

Application verification: 294 Python tests and 25 frontend contract checks. The browser check exercised real local retrieval, source-backed recipient insertion, editable drafts and the disabled email-app handoff before review. No email client was opened and no email was sent. Screenshots: `docs/guided-market-email-preview.png` and `docs/guided-market-review-preview.png`.

## Reproduction

```sh
python3 scripts/report_guided_confirmation.py
python3 -m unittest discover -s tests
node tests/frontend_contract.js
./run.sh --port 8766
```

Evidence: `data/market_benchmark_v3/evidence.jsonl.gz`, manifest and protocol in the same directory; `reports/market_benchmark_v3_cases.csv`; frozen test requests and selection; `docs/market-benchmark-v2-results.md` for the preceding negative result. Paid benchmark commands reuse saved outputs. Future model tuning requires new final cases. The business focus remains a hypothesis for university technology-transfer teams; interviews and stakeholder feedback are still required.


Additional live browser QA returned three academic matches and one company match, generated a first-person model email to the published route, and kept the email-app button disabled before review. 8 additional requests cost $0.009481; combined evaluation + browser QA cost $2.776687, still below $3. No email app opened. These checks are separate from the ten-case benchmark. Proof: `docs/guided-market-live-review-preview.png`.
