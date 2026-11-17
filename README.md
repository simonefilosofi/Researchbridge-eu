# ResearchBridge EU

An agentic AI service connecting European university research with scientific collaborators, industry needs and opportunities.

## Project status

The backend implements a European project catalogue, a 250-project semantic RAG pilot, scoped scientific and industry investigators, selective coordination and proposal verification. Contact discovery, versioned outreach drafts, exact-message approval, mock sending and safe refresh are implemented. The HTML interface remains the final phase.

The first paid development comparison completed 20 investigations and six selected reviews for an estimated $0.0479. L4 completed 10/10 cases technically; the single agent completed 9/10. Both missed the industry part of one combined request. These are small-sample execution results, not independent usefulness scores. A version 2 candidate addresses duplicate structured messages and incomplete evidence investigation; all 164 offline tests pass. The candidate is committed and its paid development comparison is complete: L4 met all ten structural outcomes, the single agent met nine, and only four of six selected verifier reviews completed. These remain structural results with independent quality grading pending. Independent quality grading, held-out evaluation and teammate setup reproduction remain pending.

An isolated query-adapter training experiment is complete: one of 40 project-disjoint synthetic test queries improved, while BM25 already achieved the same top-one score. The adapter remains disabled; see the experiment report for limitations.

The retained catalogue contains 5,887 European education-institution records and 82,813 project records with European participation. These categories include similar education bodies and historical projects; they are not counts of verified universities or currently open collaborations. See the coverage and freshness reports for definitions.

## Repository structure

```text
docs/       Implementation plan and source research
scripts/    Standard-library data preparation and feasibility experiments
data/       Source manifest, examples and local snapshots
reports/    Tracked coverage, freshness and experiment results
tests/      Deterministic retrieval and safe-rebuild checks
runtime/    Local SQLite database; excluded from Git
```

## Documentation

- [Implementation plan](docs/implementation-plan.md)
- [Development source review and version 2 candidate](docs/development-review-v2.md)
- [Version 2 paid comparison and remaining failures](docs/development-comparison-v2.md)
- [Version 3 generation constraints](docs/development-controls-v3.md)
- [Data sources and feasibility](docs/data-sources.md)
- [University project discovery](docs/university-project-discovery.md)
- [European data coverage and freshness](docs/data-coverage.md)
- [Refresh feasibility experiments](docs/refresh-feasibility.md)
- [Retrieval development evaluation](docs/retrieval-evaluation.md)
- [Semantic RAG pilot, commands and actual results](docs/rag-pilot.md)
- [Embedding adapter training experiment](docs/embedding-adaptation.md)
- [Scientific collaboration agent and development checks](docs/scientific-agent.md)
- [Five-case scientific-agent acceptance check](docs/scientific-acceptance.md)
- [Industry evidence and investigator](docs/industry-investigation.md)
- [Selective coordinator and shared budgets](docs/coordinator.md)
- [Selective proposal verifier and version binding](docs/proposal-verification.md)
- [Editable outreach, exact-message approval, mock submission and recovery](docs/outreach.md)
- [Official-page contact extraction, provenance and recipient confirmation](docs/contact-discovery.md)
- [Safe monthly refresh, snapshots and scheduling configuration](docs/data-refresh.md)
- [Pilot evaluation protocol, cases, rubric and evidence freeze](docs/evaluation-protocol.md)
- [Single-agent baseline and development comparison runner](docs/evaluation-runner.md)
- [Offline historical assessment without API credit](docs/offline-assessment.md)
- [First paid development comparison and reviewer packets](docs/development-comparison-v1.md)

## Run the existing scripts

Use Python 3 from the repository root. The scripts use only the standard library. Data/BM25 scripts need no model credentials; the new semantic RAG commands require the ignored local `.env` described in [the pilot guide](docs/rag-pilot.md).

```sh
python3 scripts/build_coverage_inventory.py
python3 scripts/check_refresh_feasibility.py
python3 scripts/build_database.py
python3 scripts/search_projects.py "algorithmic collusion recommender systems"
python3 scripts/read_project.py 101306931
python3 scripts/evaluate_retrieval.py
python3 scripts/research_workflow.py "I study paediatric tumour segmentation and seek comparable research." --method semantic
python3 -m unittest discover -s tests -v
```

The first rebuilds the main inventories from local archives. The second uses real processed snapshots in a temporary SQLite database to test repeat imports, simulated changes and rollback. It does not start the service or configure scheduled updates.

The database builder atomically creates `runtime/researchbridge.db` from the prepared inventories. BM25 search returns source excerpts, CORDIS URLs and academic participants. It defaults to scheduled, signed projects with a non-ended academic participation. Use `--status all` for historical records, `--country IT` for academic participants in Italy and `--as-of YYYY-MM-DD` for reproducible date filtering. This is lexical retrieval, not a verified collaboration recommendation. See [retrieval behaviour](docs/retrieval.md).

The local project folder includes the collected snapshots. `data/raw/` and `data/processed/` are excluded from Git. The source manifest and [data setup instructions](data/README.md) explain how to provision another machine. Audit reports under `reports/` remain tracked.

## Development order

1. Inspect data quality and define expected evaluation outcomes.
2. Build local retrieval and one grounded agent workflow.
3. Add distinct scientific, industry and verification roles with conditional routing.
4. Add outreach controls, persistence and operational checks.
5. Evaluate the backend, then implement the HTML/CSS/JavaScript interface.

Three labelled development cases now cover similarity, a complementary lead and missing-information clarification. The two retrieval queries return the expected candidate first, but one also returns a known domain-mismatched result; The semantic pilot now adds generation and clarification checks, with documented failures that must be resolved before L4. These are development diagnostics, not a final benchmark.

The service investigates market potential. Actual validation requires stakeholder evidence. Email submission always requires explicit approval of the exact reviewed message; initial sending is mocked.

## Outreach backend milestone

Selected verified proposals can now produce saved editable email drafts. Approval binds the exact recipient, subject, body and active proposal context. Atomic mock submission, duplicate handling, rejected/unknown outcomes and explicit restart recovery are implemented in a separate local application SQLite file. Coordinator CLI runs also retain their results. See [commands and limitations](docs/outreach.md). No real email delivery is connected.

All 89 tests pass. One real inexpensive-model draft passed 10 predeclared edit/approval/mock-submission checks; generation cost was approximately $0.00071. These are development controls, not proof of outreach quality or market validation. Contact discovery/storage is now implemented for a small registry of official pages. The safe monthly refresh command is now implemented; next, freeze the pilot for backend evaluation and teammate reproduction. Build the HTML interface last; expand embedding coverage and sectors after the smaller version works. Contact suggestions and generated drafts never trigger sending: the user reviews the recipient and message and explicitly submits the exact approved version (mocked for the course).

## Contact discovery milestone

Five official entry pages for four European entities now support bounded contact extraction, cached source provenance, purpose filters and explicit recipient confirmation before drafting. Missing addresses remain official page links. The pilot is manually registered, not a general search across the catalogue; the safe refresh command is now implemented, while schedule activation remains pending. All 105 tests pass, and nine source-inspected replay checks pass. See [usage and limitations](docs/contact-discovery.md).

## Refresh milestone

The safe refresh command checks current ROR/CORDIS releases, stages catalogue and existing-pilot updates, reuses cached vectors, and publishes a matching catalogue/pilot/cache snapshot. Registered contact checks record partial failures separately and do not modify reviewed messages. All 122 tests pass. A full-size rebuild reused all 477 cached passage embeddings; current live archive checks found no changes. No scheduler is installed; see [commands, the 30-day gate and generated configuration](docs/data-refresh.md).

## Agreed evaluation sequence

Measure the frozen current pilot first on development cases, then choose at most one or two targeted improvements and repeat controlled comparisons. Prioritise retrieval approaches and, if useful, one model comparison; expand projects/sectors or adapt embeddings only for a diagnosed need. Change one factor at a time and rerun relevant baselines on each expanded corpus. Reserve unseen final cases for the concluding comparison, with anonymised teammate review, cost/failure reporting and setup reproduction. Keep time for the HTML interface last. The concrete protocol, development/held-out case specifications and evidence-preparation manifest are now saved; the comparison harness and final quality results remain pending. See [Phase 6 of the implementation plan](docs/implementation-plan.md#phase-6--freeze-and-evaluate-the-backend).

## Evaluation preparation milestone

Ten development cases, six unexecuted held-out cases and five common workflow scenarios now have explicit expectations and a 0–2 quality rubric. Evidence/model/script fingerprints and a separate public-contact-only snapshot are prepared. Run `python3 scripts/prepare_evaluation.py --check` for a read-only integrity check. All 128 tests pass; no new provider calls or architecture evaluation runs occurred. The same-tools baseline and comparison adapters are now implemented; next commit the execution snapshot, review grading, then run development. See [protocol and limits](docs/evaluation-protocol.md).

## Development runner milestone

The same-tools single-agent baseline, frozen L4 adapter, paired selective verification, spending ledger and anonymised grading exports are implemented. All 150 tests pass. `python3 scripts/evaluation_runner.py` performs a zero-inference-cost preflight; the current uncommitted tree prevents paid execution under the agreed protocol. No development/final quality comparison has run. See [runner commands and limitations](docs/evaluation-runner.md).

## Offline assessment milestone

With no API credit, twelve historical outputs were reviewed retrospectively against retained sources, and four coordinator runs replayed exactly using 25 recorded responses with HTTP blocked. All 158 tests pass; no new generation, embeddings or held-out evaluation occurred. Exact evidence links match, but missing problem evidence, incomplete citation coverage and premature use of planned outputs remain quality issues. A public-source packet and blank teammate grading template are available under `runtime/offline_review_v1/`. See [results and limitations](docs/offline-assessment.md). The matched architecture comparison and independent grading remain pending; this is not a new benchmark win.

## First paid development run

The ten-case A0/A1 development comparison and six selected A2 reviews have run with real provider responses: 108 paid requests, estimated total $0.04791528. L4 technically completed 10/10 investigations versus 9/10 for A0; all requested sections/expected gaps were present in 9/10 versus 8/10. These are structural outcomes, not quality accuracy. Both missed the industry section of the combined request, and A0 retained one duplicated-JSON parser failure. Independent usefulness/factuality grading is pending; final cases remain unexecuted. [Results and transport/timing limits](docs/development-comparison-v1.md).


A v3 candidate now restricts planner action choices to the intake scope and binds verifier status choices to individual claim kinds. Runtime validation remains in place. All 169 offline tests pass; no paid v3 evaluation has run. See [the control changes](docs/development-controls-v3.md).
