# ResearchBridge EU

An agentic AI service connecting European university research with scientific collaborators, industry needs and opportunities.

## Project status

Data research, broad source collection and refresh feasibility experiments are complete. The application, retrieval index, specialist agents and HTML interface have not been implemented. The interface is the final implementation phase.

The retained catalogue contains 5,887 European education-institution records and 82,813 project records with European participation. These categories include similar education bodies and historical projects; they are not counts of verified universities or currently open collaborations. See the coverage and freshness reports for definitions.

## Repository structure

```text
docs/       Implementation plan and source research
scripts/    Standard-library data preparation and feasibility experiments
data/       Source manifest, examples and local snapshots
reports/    Tracked coverage, freshness and experiment results
```

## Documentation

- [Implementation plan](docs/implementation-plan.md)
- [Data sources and feasibility](docs/data-sources.md)
- [University project discovery](docs/university-project-discovery.md)
- [European data coverage and freshness](docs/data-coverage.md)
- [Refresh feasibility experiments](docs/refresh-feasibility.md)

## Run the existing scripts

Use Python 3 from the repository root. The two current scripts use only the standard library; they do not require model credentials.

```sh
python3 scripts/build_coverage_inventory.py
python3 scripts/check_refresh_feasibility.py
```

The first rebuilds the main inventories from local archives. The second uses real processed snapshots in a temporary SQLite database to test repeat imports, simulated changes and rollback. It does not start the service or configure scheduled updates.

The local project folder includes the collected snapshots. `data/raw/` and `data/processed/` are excluded from Git. The source manifest and [data setup instructions](data/README.md) explain how to provision another machine. Audit reports under `reports/` remain tracked.

## Development order

1. Inspect data quality and define expected evaluation outcomes.
2. Build local retrieval and one grounded agent workflow.
3. Add distinct scientific, industry and verification roles with conditional routing.
4. Add outreach controls, persistence and operational checks.
5. Evaluate the backend, then implement the HTML/CSS/JavaScript interface.

The service investigates market potential. Actual validation requires stakeholder evidence. Email submission always requires explicit approval of the exact reviewed message; initial sending is mocked.
