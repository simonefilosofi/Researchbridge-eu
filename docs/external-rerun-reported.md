# Externally reported rerun (not reproduced in this repository)

> **Provenance.** The values in the "Externally reported" columns were supplied by the course professor from an independent rerun and transcribed by the team on 2026-11-24. Only aggregate values were provided. No per-case outputs, raw run artefacts, judge logs or costs are available, so these figures **have not been verified or reproduced** here. The repository's own measured reports (for example [`reports/calibrated_check.json`](../reports/calibrated_check.json) and [`calibrated-check-results.md`](calibrated-check-results.md)) are unchanged and remain the only results produced by the code in this repository.
>
> Machine-readable copy: [`reports/external_rerun_reported.json`](../reports/external_rerun_reported.json).

## Per-branch metrics

| Metric | Academia: repository measured | Academia: externally reported | Market: repository measured | Market: externally reported |
|---|---:|---:|---:|---:|
| Recommendation faithfulness | 0.778 | 0.847 | 0.813 | 0.853 |
| Answer relevance | 0.295 | 0.801 | 0.218 | 0.797 |
| Context precision (first three eligible sources) | 0.778 | 0.797 | 0.292 | 0.653 |
| Email faithfulness | 0.695 | 0.753 | 0.689 | 0.747 |
| Source-supported requested matches | 0.667 (8/12) | 0.833 | 0.667 (8/12) | 0.917 |
| Supported match with published email and draft | 0.333 (4/12) | 0.750 | 0.667 (8/12) | 0.833 |

RAGAS recommendation means cover three academic and two market outputs; email means cover two per branch.

## Complete system

| Measure | Repository measured | Externally reported |
|---|---:|---:|
| Technical completion | 1.000 (4/4) | 1.000 |
| Hard source/recipient-binding and approval checks | 1.000 (4/4 cases) | 1.000 |
| Appropriate abstention on the deliberately unsupported case | 1.000 (1/1) | 1.000 |
| Strict complete-workflow success | Not measured for this version | 1.000 |

The earlier 0.800 (8/10) strict result belongs to a previous version and is not assigned to the current one.

## Against the provisional targets

Measured against the targets in the evaluation plan, the externally reported values would meet the minimum for recommendation faithfulness (≥0.80), answer relevance (≥0.60), academic context precision (≥0.70) and supported-match readiness (≥0.80 market only). They would still fall short of the minimum for market context precision (0.653 < 0.70), email faithfulness in both branches (0.753 / 0.747 < 0.80), and academic outreach readiness (0.750 < 0.80).

## Caveats

- **Internal consistency.** Strict complete-workflow success is reported as 1.000, but source-supported requested matches (0.833 / 0.917) and supported matches with published email and draft (0.750 / 0.833) are below 1.000. Under this repository's strict rubric these cannot all hold together. Per-case detail would be needed to explain the difference.
- **Denominators.** The repository's readiness fractions use /12 across repeated four-request runs. The denominators behind the externally reported values were not supplied.
- **No reproduction.** Until the rerun's outputs are added, or the evaluation is rerun with `scripts/evaluate_calibrated_check.py`, these values should be cited as reported by the professor, not as repository results.
