# Data

Public source snapshots and derived European institution/project inventories.

- `sources.json`: provenance, download URLs, file sizes and archive SHA-256 hashes.
- `examples/university_projects.json`: small, attributed manual discovery examples.
- `raw/`: original archives and source/API responses, retained locally and excluded from Git.
- `processed/`: generated compressed JSON Lines inventories, retained locally and excluded from Git.

See [data coverage](../docs/data-coverage.md), [data sources](../docs/data-sources.md) and the tracked [coverage summary](../reports/coverage_summary.json).

Run from the repository root:

```sh
python3 scripts/build_coverage_inventory.py
```

The builder expects the four archives listed in `sources.json` under `data/raw/`. Files are copied into the local repository folder; Git clones will not include them. A download/refresh command has not been implemented. To provision another machine, obtain the archives from the manifest or copy the retained snapshots. Check SHA-256 when using these exact versions; CORDIS URLs may now serve a different snapshot.

The builder regenerates the primary ROR/CORDIS inventories and base coverage summary. Publication samples and extra audit results were prepared separately during source research. It is a research-data builder, not an atomic production refresh service.

Attribution: ROR version DOI in the manifest (CC0 registry metadata; preserve underlying location attribution), European Commission CORDIS programme data (reuse notices in retained catalogue metadata), and OpenAlex API metadata (CC0). Original university pages and full text require their own reuse checks.

After preparing the inventories, run `python3 scripts/build_database.py` from the repository root to create the local search database under `runtime/`. This generated database is excluded from Git. See [retrieval documentation](../docs/retrieval.md).
