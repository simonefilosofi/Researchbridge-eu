# Data

For the current course app, start with [reproducible release setup](../docs/reproducible-setup.md). Its public academic and market packages restore the required indexes without the raw catalogue or new document-embedding calls. The inventory-builder instructions below concern historical full-catalogue research.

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

### Synthetic research-journey evaluation

`realistic_evaluation/cases.json` holds 10 fictional implementation-assistant-authored researcher requests, six predetermined repetitions and one clarification follow-up. `protocol.json` freezes scoring and product/input hashes. `reviewer_diagnostic_cases.json` contains six additional explicitly stipulated fictional evidence controls, authored after the primary reviews to diagnose grader errors; they never replace primary scores. `evidence.jsonl.gz` plus its checksum manifest retains source pools, raw provider payloads/responses, first outputs, grades, ledger, code snapshots and job bindings, excluding credentials and the application database. Restore historical JSON for offline report regeneration with `python3 scripts/report_realistic_workflow.py --restore-evidence`. No actual PhD participants, interviews, user satisfaction or human review are represented by these files. The synthetic PDF fixture is in `output/pdf/`.

### Outreach-readiness evidence

`outreach_readiness/` preserves new frozen synthetic cases/protocol, nine attributed official-source contact excerpts, the previous public contact registries, a primary evidence archive and a separate post-final development archive. Source/scientific model comparisons reuse declared frozen inputs; their scores are not replacements for the fresh primary result. Restore ignored historical JSON with `python3 scripts/report_outreach_readiness.py --restore-evidence`. Public office/referral routes are not proof of project-investigator identity, interest or deliverability.

### Contact-policy comparison

`contact_policy/` contains the unchanged consumed requests, frozen paired protocol, portable source/prompt/first-answer evidence, exact shared market control, and the deployment decision. Both arms retain all ten cases and the original eight-case outreach denominator. `deployment.json` records the sole post-experiment default change; explicit arm policies and scores are unchanged. Restore ignored runtime JSON and regenerate the report with `python3 scripts/report_contact_policy.py --restore-evidence`. This is development evidence using synthetic requests and a supplementary model judge.
