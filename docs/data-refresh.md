# Safe monthly refresh

`scripts/refresh_data.py` now checks official bulk releases, stages/validates a changed academic catalogue and existing semantic pilot, and checks the registered contact pages. It never sends messages, expands pilot membership or changes user-reviewed outreach. All code uses the Python standard library.

## Commands and operating policy

Run from the repository root, between investigations:

```sh
# Read-only status; no download, model call or refresh.
python3 scripts/refresh_data.py --status

# Refresh when 30 days have elapsed since the last successful selected live check.
python3 scripts/refresh_data.py

# Check now, even if not yet due.
python3 scripts/refresh_data.py --force

# Explicit catalogue-only check; contact checking remains a separate requirement.
python3 scripts/refresh_data.py --force --skip-contacts

# Validate retained archives and rebuild locally. Skips all contact/network checks.
# Does not advance any live-check success date.
python3 scripts/refresh_data.py --offline --rebuild
```

`--runtime PATH` and `--data PATH` select an isolated runtime and source-data directory. That runtime needs initial catalogue, pilot and embedding-cache files if a rebuild is necessary; source provisioning is described in [data setup](../data/README.md). It is not a bootstrap downloader for a completely empty installation. `--offline` means no source/contact network checks, but changed or missing embeddings can still require the configured embedding provider during a rebuild; a missing key/provider failure stops publication. The unchanged full-size rebuild needed no API calls.

A normal invocation performs only a lightweight due check until the selected live refresh is due. A failure does not advance the successful-live-check date. `--force` retries sooner. A catalogue-only success does not satisfy a later request that also includes contact checks. Offline replay has its own visible origin and never becomes a live-success claim.

Stop any long-running application process before maintenance and start it again afterwards. Reader modules resolve one snapshot directory at process import, so existing processes stay pinned to their old view. New processes use the newly published view. This local prototype has a refresh-process lock, not a reader/writer coordination service. The HTML server must preserve this maintenance/restart rule when it is added.

## Acquisition and validation

- Discover the latest ROR v2 release through the documented Zenodo concept-record search. Validate its advertised archive MD5, retain the version DOI and compute local SHA-256 provenance. [ROR release discovery](https://ror.readme.io/docs/zenodo).
- Fetch the three registered CORDIS export URLs. Store ETag/Last-Modified response validators; subsequent requests can use conditional GET. A 304 response is accepted only with prior validators and a retained archive whose SHA-256 still matches. The first check may download all three archives because the original manifest has no HTTP validators.
- Check compressed/expanded size limits and ZIP CRCs before parsing. Read archive members by name rather than extracting arbitrary paths. Fail closed on malformed CSV boundaries, schema/data errors, duplicate IDs, invalid dates and broken participation references.
- Build a complete SQLite catalogue and its BM25 index in staging. An institution/project/participation count change outside ±20% stops publication for manual investigation; no blind override is exposed. This guard is a heuristic, not proof of upstream export completeness. Missing records in a new full export do not prove a real-world project has closed.
- Keep existing pilot project IDs. Refresh their text, title, dates and participation context from the staged catalogue, rebuild passages/BM25, and stop if a pilot member is missing or has an empty objective. Do not reselect projects based on test queries.
- Copy the current embedding cache into staging. Existing model/content keys are reused; only changed or missing title-plus-passage inputs are embedded. Changing only contact data, participation metadata or source dates does not require a passage embedding. A model change requires an explicitly reviewed `--force --rebuild` when archives are otherwise unchanged. More than 1,000 missing embeddings stops for inspection; indexing uses a shared 180-second embedding budget, 16 items per batch and no generation-model calls. Partial indexing failures retain available usage events in the failed report and do not publish an incomplete cache.
- Check that every staged passage has a finite, nonzero vector of consistent dimensions before publication.

Refresh does not embed the full catalogue or add sectors. Curated industry evidence notes are not automatically rewritten or marked fresh: they still require source/content review. Contact checks cover only the registry, not every institution or every possible company page. Research availability, willingness and demand remain unverified.

## Publication and history preservation

A successful changed rebuild creates:

```text
runtime/evidence_snapshots/SNAPSHOT_ID/
  manifest.json
  raw/                         # exact validated archives
  processed/                   # rebuilt source inventories
  researchbridge.db            # catalogue and BM25
  rag_pilot.db                 # fixed membership, refreshed passages and BM25
  rag_embeddings.db            # reused and new vectors

runtime/evidence_current -> evidence_snapshots/SNAPSHOT_ID
```

The whole staged directory is moved into the snapshot directory, then a single relative symlink is replaced atomically. Readers cannot pick up a new catalogue with an old pilot/cache from a partly published bundle. The pointer is the publication commit. A process interruption before that replacement leaves the old view active. If interruption happens afterwards but before the audit-state write, the committed manifest retains complete source provenance for the next invocation; `--status` also exposes that manifest. An interrupted audit may still say `running`, which is not proof a process is currently alive.

Snapshots and the original legacy files are retained; there is no automatic cleanup or rollback tool. Old source versions remain available for audit. Stop the application before manually repairing a pointer. Do not run legacy builders or manual indexing against published snapshots. The indexing function rejects writes into published snapshot caches; use refresh to construct a replacement. Storage grows with retained snapshots and must be managed deliberately after the course prototype.

The evidence builder was refactored into an import-safe `build_inventory(...)` function with explicit input/output paths and ROR release/checksum arguments. Its original CLI remains a pinned-source preparation command, not the scheduler entry point.

Application history stays in `runtime/application.db` and is never replaced by catalogue publication. The separate contact phase appends checking/route history there; it does not update message versions, approvals or send operations. Failed contact checks preserve dated earlier evidence and mark recheck failures. Catalogue publication and contact checks are separate transactions: if contacts fail after a catalogue is published, the overall result is partial, and the successfully published catalogue remains active. This is reported rather than described as a global rollback.

Existing source-bound proposal reviews become stale when their retained academic source changes. The refresh never edits an email recipient or grants approval. Contact discovery/refresh and draft generation remain separate from explicit recipient confirmation, final message review and user-initiated mock submission.

## State and scheduling

`runtime/refresh_state.json` retains the last attempt, selected-live success, catalogue success, validators and report. `refresh_last_report.json` retains the latest completed attempt report. Failed attempts do not advance success dates. An interrupted process releases its OS file lock; lock files can remain without blocking future work. Concurrent refreshes fail before changing state. Unexpected changes or failed embedding/validation keep the active catalogue untouched.

Monthly automation is **not installed**. On macOS, generate a reviewable launchd configuration:

```sh
python3 scripts/refresh_data.py --print-launchd > runtime/eu.researchbridge.refresh.plist
```

This only prints configuration. It includes the actual Python interpreter, absolute project/runtime/data paths, a start-at-load invocation, a daily timer and local log paths. Daily invocations perform the 30-day due check; network refresh happens when due. This provides catch-up opportunities after sleep and retries when an overdue refresh fails. It is not a claim that a sleeping/offline laptop refreshes continuously. If installed later, the job needs access to the local source files, network and configured embedding credentials. Do not add `--force` to the daily job.

No job has been loaded into launchd, no cron entry created and no remote service configured. Installing the generated file is a separate deployment action after reviewing the intended machine and runtime paths.

## Validation and practical limits

- **122 tests pass**, including 17 refresh tests. Controls cover unchanged/conditional downloads, corrupted data, ROR checksum mismatch, suspicious count drops, missing pilot members, only-changed embedding work, incomplete/provider-failed embedding indexes, offline truthfulness, interruption before/after publication, locking, component partial results and preservation of an already-approved message.
- An isolated full-size rebuild used **82,813 projects, 5,887 institutions, 441,336 participations and 250 pilot projects/477 passages**. It reused every existing embedding; no model/embedding API request occurred. Original databases were unchanged and offline replay did not advance live-success dates.
- Actual downloads of all three CORDIS archives matched retained SHA-256 values. Actual ROR metadata reported the retained v2.15 release and matching archive checksum. Their exact responses were replayed through production acquisition/state code because Python networking is restricted in the tool sandbox. This validates downloaded content and refresh logic, not uninterrupted Python live transport or a scheduled unattended run.
- Synthetic changed-source tests exercise publication/re-embedding; no new upstream release was available in the live check. Control tests do not measure recommendation quality or prove all future publisher schemas are supported.

See [full-size replay](../reports/refresh_fullsize.json), [live source checks](../reports/refresh_live_check.json) and [development summary](../reports/refresh_development.json). Existing frozen evaluation manifests/results are not overwritten. After refreshing, freeze a new evidence snapshot for any new evaluation and compare methods on that same snapshot; do not mix old/new corpus fingerprints. Optional trained query adapters require their matching corpus fingerprint and remain disabled by default.
