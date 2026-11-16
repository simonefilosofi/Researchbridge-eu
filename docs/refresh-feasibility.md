# Refresh feasibility: experiments and limits

Test date: 16 November 2026. Conclusion: the core source-check and local database-update mechanics are feasible and have been exercised. This is an isolated feasibility probe, not a deployed refresh service or a completed production refresh command.

## Live source checks

**CORDIS Horizon Europe:** an actual HEAD request returned HTTP 200, an ETag and Last-Modified timestamp. A subsequent conditional HEAD and conditional GET using that ETag returned HTTP 304 Not Modified. We can therefore check this distribution without downloading its complete archive again when unchanged. This result applies to this endpoint as tested, not a guarantee for every source/distribution. The HTTP Last-Modified timestamp was 10 November 2026; the project's table timestamp inside the retained ZIP was 5 November. These describe different layers and must remain separate.

**ROR:** the current documented Zenodo release-search request returned release 23500708. Its advertised archive MD5 matched the retained archive's independently calculated MD5. Thus release metadata and checksums can identify whether our retained ROR release has changed. The first concept-record endpoint attempt failed at DNS resolution; a documented search endpoint then succeeded. Timeouts and failed source checks must preserve last-success state rather than label the data refreshed. [Release discovery documentation](https://ror.readme.io/docs/zenodo).

Raw release metadata and selected HTTP response headers are retained in reports/refresh_feasibility/. The compact [source-check results](../reports/refresh_feasibility/source_checks.json) record the actual responses.

## Local database refresh probe

The script scripts/check_refresh_feasibility.py loaded the real processed institution/project snapshots into an isolated temporary SQLite database using stable IDs, hashes and transaction-bound state updates. It did not modify production assets, call a model or send messages. It used a deliberately simple probe schema; importing relationships, cited-version storage and the final search index still require implementation.

| Check | Evidence / result |
|---|---|
| Initial import | 5,887 institutions and 82,813 distinct projects loaded |
| Unchanged repeat import | Same payloads and counts; only the success-marker SQL write occurred |
| Changed record | One real record copied with a clearly synthetic title change; update applied to the same ID |
| Invalid input | Synthetic invalid timestamp rejected; previous database and last-success marker unchanged |
| Interrupted publication | Exception deliberately raised after an upsert, before commit; transaction rolled back data and state |
| Integrity | SQLite integrity check returned ok |

Measured on the current machine: initial local import approximately 1.39 seconds; unchanged replay approximately 1.17 seconds; full probe approximately 8.27 seconds. The temporary database was about 336 MB. These exclude network downloads, search-index construction, embeddings and production migration/versioning; they are not end-to-end latency guarantees.

Re-run:

```sh
python3 scripts/check_refresh_feasibility.py
```

The script uses the standard library and retained processed inputs, creates a temporary database and deletes that database afterward. Its [result file](../reports/refresh_feasibility/local_results.json) is retained. Simulated changes and failures demonstrate the mechanics; no future upstream release was available to test.

## What the evidence supports

A minimal refresh command can check ROR release metadata and the tested CORDIS distribution validator, skip unchanged downloads, validate inputs, and publish SQLite changes transactionally without duplicate IDs. Scheduling that command is a later operational step. Scheduled execution has not been configured or tested.

OpenAlex ordinary read access was tested earlier. Changed-since sync filters require an eligible paid plan, so free daily incremental mirroring is not assumed. [Current filter documentation](https://help.openalex.org/api/filtering/). OpenAIRE ingestion remains documentation-backed rather than execution-tested.

Still required: real changed-release ingestion, deletion/merger and participation reconciliation, previous cited source versions, lexical/embedding index updates, full snapshot publication/recovery, deployed scheduling, monitoring and latency checks on teammates' machines. Upstream timeliness and actual collaboration availability cannot be established by a successful sync.

The existing coverage builder directly rewrites research exports and uses pinned archives; it is not the production refresh command. Reuse its validated parsing inside a staged refresh implementation rather than scheduling the builder unchanged.
