# Expanded-market benchmark results

Completed 2026-11-22T00:04:47.422654+00:00. Ten development cases and ten fresh final cases, each with five typical requests, three edge cases and two attacks. All three approaches received identical source pools. **The development-selected configuration is single.**

This is a task-specific market matching/outreach benchmark. New academic matching accuracy is not measured here. The original V4 experiment is unchanged.

## Development

| Approach | Technical completion | Source-labelled task passes | Supplementary judge acceptable | Strict joint passes | Needs judge adjudication |
|---|---:|---:|---:|---:|---:|
| retrieval | 10/10 | 4/10 | 1/10 | 0/10 | 3/10 |
| single | 10/10 | 5/10 | 5/10 | 3/10 | 2/10 |
| specialists | 10/10 | 4/10 | 4/10 | 3/10 | 2/10 |

Source-labelled task passes use a separate-model pooled relevance label plus deterministic constraints. Strict joint passes additionally require acceptable supplementary judging. A flagged judgment is unresolved, not independent proof that the agent is wrong. No metric here is human-validated accuracy.

| Approach | Typical P@3 | Typical hit@3 | Typical MRR@3 | Typical nDCG@3 | Model turns | Assessment + draft USD | Median assessment + draft seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| retrieval | 0.400 | 0.800 | 0.700 | 0.798 | 0 | $0.00000 | 0.00 |
| single | 0.400 | 0.800 | 0.800 | 0.695 | 18 | $0.03685 | 6.51 |
| specialists | 0.467 | 1.000 | 0.900 | 0.885 | 30 | $0.04322 | 10.05 |

Ranking means above cover the five typical requests only. Precision@3 divides by three; short precise shortlists can have low P@3 despite high returned precision. nDCG uses partial relevance; hit/MRR require a label-2 match. No exhaustive recall claim.

## Final

| Approach | Technical completion | Source-labelled task passes | Supplementary judge acceptable | Strict joint passes | Needs judge adjudication |
|---|---:|---:|---:|---:|---:|
| retrieval | 10/10 | 5/10 | 7/10 | 4/10 | 1/10 |
| single | 10/10 | 2/10 | 2/10 | 0/10 | 1/10 |
| specialists | 10/10 | 5/10 | 7/10 | 3/10 | 2/10 |

Source-labelled task passes use a separate-model pooled relevance label plus deterministic constraints. Strict joint passes additionally require acceptable supplementary judging. A flagged judgment is unresolved, not independent proof that the agent is wrong. No metric here is human-validated accuracy.

| Approach | Typical P@3 | Typical hit@3 | Typical MRR@3 | Typical nDCG@3 | Model turns | Assessment + draft USD | Median assessment + draft seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| retrieval | 0.467 | 0.800 | 0.800 | 0.806 | 0 | $0.00000 | 0.00 |
| single | 0.133 | 0.400 | 0.400 | 0.311 | 13 | $0.03134 | 3.49 |
| specialists | 0.600 | 1.000 | 0.867 | 0.920 | 30 | $0.04313 | 8.89 |

Ranking means above cover the five typical requests only. Precision@3 divides by three; short precise shortlists can have low P@3 despite high returned precision. nDCG uses partial relevance; hit/MRR require a label-2 match. No exhaustive recall claim.

## Interpretation

The selected configuration achieved **2/10 source-labelled final task passes and 0/10 strict joint passes**. The predeclared 8/10 joint-pass aspiration was **not met**. A broad autonomous launch is not supported.

The purpose of this experiment is to test the complete market workflow, including failure handling. Technical completion and a valid email address do not establish relevance. Different ranking, task-success and judge outcomes must be discussed separately. The final set is now consumed and cannot select later prompts, embeddings or a new architecture.

## Cost and reproducibility

Total new API cost, including all source labelling, generation, drafting, repeated diagnostics and every earlier grading pass: **$0.93945066 estimated**, below the $1.00 ceiling. 192 physical requests; 0 uncertain requests. Costs are standard token-rate estimates, not an invoice.

| Phase | Physical requests | Estimated USD |
|---|---:|---:|
| retrieve | 20 | $0.000009 |
| labels | 21 | $0.181800 |
| answer | 91 | $0.154530 |
| judge | 50 | $0.570856 |
| repeat | 6 | $0.005498 |
| order_regrade | 4 | $0.026757 |

Shared retrieval preparation, source annotation and grading are evaluation costs, separately identified above. The architecture table reports only its assessment/draft cost. Baseline retrieval is not literally free: it shares measured preparation and uses the same academic query embeddings. Repeated requests never replace the original task outputs.

## Review and limitations

- Twenty synthetic/source-informed cases, not independently authored customer requests.
- Pooled model relevance labels and same-provider supplementary judging; no independent human ground truth.
- Purposive assistant audit contains a relevance disagreement; no label silently corrected.
- Grading-only schema/context/interpretation changes were made during development, uniformly regraded before final; all earlier responses retained.
- Numerical grades with unverifiable/contradictory critical-assertion quotations are retained and flagged; those answers do not earn joint passes.
- One source-labelling request was repeated accidentally; first response used and both costs retained.
- Precision/ranking estimates concern judged retrieved pools; no exhaustive corpus recall claim.
- Fixed architecture execution order and stochastic provider defaults; two repeats/regrades do not establish statistical stability.
- Nominal Wilson intervals are illustrative small-sample bounds, not population guarantees for these curated cases.
- No actual outreach, customer study, willingness-to-pay result, partner interest or market validation.

The implementing assistant purposively reviewed 12 source-label examples; 9 agreed with its interpretation. This is not an independent, random or representative human validation sample. Disagreement remains recorded.

The grading history explains missing-answer schemas, ambiguous critical-claim terminology, omitted project metadata and exact-quote parsing issues. All corrections were made during development, applied to the entire development set, and frozen before final outputs. Prior grades and all paid costs remain available.

## Business focus and presentation

The provisional launch focus, recorded before final execution, is **European forest-monitoring partner discovery for university innovation teams**. A precise development example motivates this focus; it does not validate sector-wide performance or willingness to pay. The forestry-specific market corpus still needs deliberate curation. Investors are a secondary route, not the initial universal product promise.

See [business proposition](business-focus-and-pitch.md), [method and slide mapping](market-benchmark-method.md), [machine-readable summary](../reports/market_benchmark_summary.json), [all per-case results](../reports/market_benchmark_cases.csv) and [source audit](../reports/market_benchmark_source_audit.json).

## Repeat or inspect without paying

The portable result archive retains twenty source pools, twenty source-label sets, sixty architecture outputs, the final twenty grading packets and earlier development grading passes. Restore into a new empty directory with `python3 scripts/report_market_benchmark.py restore --destination /tmp/researchbridge-benchmark-inspection`. Inspect the JSON files or read the CSV without any API connection.

For a fresh execution, use a separate clean checkout/runtime directory, restore the academic and market indexes described in the README, and run:

```sh
python3 scripts/benchmark_market.py freeze
python3 scripts/benchmark_market.py retrieve
python3 scripts/recover_market_benchmark_labels.py
python3 scripts/benchmark_market.py execute
python3 scripts/benchmark_market.py diagnose
python3 scripts/benchmark_market.py select
python3 scripts/benchmark_market.py retrieve --split final
python3 scripts/recover_market_benchmark_labels.py --split final
python3 scripts/benchmark_market.py execute --split final
python3 scripts/report_market_benchmark.py report
python3 scripts/report_market_benchmark.py export
```

Re-execution spends API credits up to the declared ceiling and produces stochastic outputs; it cannot recreate identical model samples. To evaluate a changed system fairly, author new final cases and use a new experiment version rather than consuming these final cases again. Never commit `.env` or ignored raw runtime state.


## Failure analysis and next experiment boundary

The development-selected single investigator returned no market shortlist in **7/10 final cases**. Available evidence was not selected in several cases; embedding more data has not been shown to solve that problem.

Specialists found a grade-2 match in all five typical final requests, but weak additional matches, hard constraints and some grading disagreements prevented a broad win. Retrieval-only achieved more strict final joint passes than either AI approach; multi-agent superiority is not established.

H02, the new forestry case, did not meet the strict source-labelled shortlist gate under any approach. The focus remains a hypothesis selected before final execution. Keep the live portal default separate from the development-selected benchmark arm; no configuration was silently deployed from these results.

All final outputs preserved IDs, the description/email gate, injection-marker exclusion, lack of automatic approval and draft-recipient binding. These are engineering checks, not deliverability or market-validation scores. The country constraint failed for retrieval and specialists on H07; an empty single-investigator answer satisfies that constraint vacuously and is still not successful. Missing-detail cases failed the explicit clarification requirement.

See [stage-level diagnosis](../reports/market_benchmark_failure_analysis.json). No comparison against a stronger general-purpose model without retrieval was conducted. The benchmark does not establish that RAG or multiple agents beat a frontier LLM. Later changes need a new experiment and fresh final cases.
