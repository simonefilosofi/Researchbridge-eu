# ResearchBridge EU

An agentic AI service connecting European university research with scientific collaborators, industry needs and opportunities.

## Project status

Data research, broad source collection and refresh feasibility experiments are complete. A persistent SQLite catalogue and BM25 project search are implemented and smoke-tested. Model-grounded generation, specialist agents and the HTML interface have not been implemented. The interface is the final implementation phase.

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
- [Data sources and feasibility](docs/data-sources.md)
- [University project discovery](docs/university-project-discovery.md)
- [European data coverage and freshness](docs/data-coverage.md)
- [Refresh feasibility experiments](docs/refresh-feasibility.md)
- [Retrieval development evaluation](docs/retrieval-evaluation.md)

## Run the existing scripts

Use Python 3 from the repository root. The current scripts use only the standard library; they do not require model credentials.

```sh
python3 scripts/build_coverage_inventory.py
python3 scripts/check_refresh_feasibility.py
python3 scripts/build_database.py
python3 scripts/search_projects.py "algorithmic collusion recommender systems"
python3 scripts/read_project.py 101306931
python3 scripts/evaluate_retrieval.py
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

Three labelled development cases now cover similarity, a complementary lead and missing-information clarification. The two retrieval queries return the expected candidate first, but one also returns a known domain-mismatched result; clarification and grounded answers remain unimplemented. These are development diagnostics, not a final benchmark.

The service investigates market potential. Actual validation requires stakeholder evidence. Email submission always requires explicit approval of the exact reviewed message; initial sending is mocked.
