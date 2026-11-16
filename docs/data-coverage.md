# ResearchBridge EU — broad European university and research coverage

Collected and processed: 16 November 2026. This updates the earlier small-corpus feasibility studies. The product should maximise obtainable European coverage through reusable bulk sources. A small manually reviewed set is for evaluation and enrichment, not a product-wide university limit.

## 1. Data actually acquired

| Inventory | Retained count | Meaning |
|---|---:|---|
| Active European education institutions | 5,887 | ROR education-category records; universities and similar research/education bodies, not individually verified universities |
| Countries and territories represented by those records | 49 | Uses the explicit location scope below; includes non-EU Europe |
| Active European research organisations, all types | 50,450 | Includes the education subset plus companies, facilities and other research organisations |
| Horizon Europe project records | 23,872 | At least one participant in the defined European country scope |
| Horizon 2020 project records | 34,384 | Same filter; largely historical |
| FP7 project records | 24,557 | Same filter; historical background |
| Distinct projects across these programmes | 82,813 | Deduplicated by programme project identifier; not a count of active opportunities |
| Projects with a European HES participant | 60,618 | HES is CORDIS's higher/secondary education category |
| Distinct European HES organisation identifiers across programmes | 2,482 | CORDIS organisation IDs, not a verified count of unique universities after cross-registry reconciliation |
| OpenAlex publication sample | 100 | Abstract-bearing works since 2024 with selected European affiliations; access smoke test, not an exhaustive or representative corpus |
| Unique author IDs in that sample | 2,466 | Publication-time authorships, including international coauthors; not a verified European/current-researcher inventory |

These are locally computed counts from retained archives and API responses. The totals are not general estimates from search snippets. The detailed [coverage summary](../reports/coverage_summary.json) contains per-programme counts and institution counts by country/territory.

## 2. Sources, provenance and access

- **ROR:** release v2.15, 20 October 2026, [version DOI](https://doi.org/10.5281/zenodo.23500708). The downloaded archive contains 146,716 global organisation records. Its advertised MD5 checksum was verified. [Bulk format documentation](https://ror.readme.io/docs/data-dump).
- **CORDIS:** official [Horizon Europe](https://data.europa.eu/data/datasets/cordis-eu-research-projects-under-horizon-europe-2021-2027?locale=en), [Horizon 2020](https://data.europa.eu/data/datasets/cordish2020projects), and [FP7](https://data.europa.eu/data/datasets/cordisfp7projects) bulk archives, discovered from [CORDIS's project downloads](https://cordis.europa.eu/projects) and the catalogue distribution records. Raw project, organisation-participation and supporting tables are retained. Distribution metadata identifies the Commission reuse notice where provided. Archive SHA-256 hashes are recorded locally for reproducibility; these hashes are not independent publisher authentication.
- **OpenAlex:** successful read-only institution and works responses using curl, without creating an account. Documentation supports retrieving an institution's works and filtering affiliations. [Institutions](https://help.openalex.org/data/institutions/), [filtering](https://help.openalex.org/api/filtering/). Retain API limits and provenance when expanding.

Earlier direct Python requests failed at DNS resolution; curl-based access succeeded subsequently. Therefore the previous statement that bulk/OpenAlex connectivity was unverified has been superseded for these successful downloads. OpenAIRE API access and blocked university portals remain unverified.

## 3. European scope and category limits

The main ROR inventory retains active organisations with at least one location tagged continent EU by ROR/GeoNames, or located in an EU27 country. Here EU is the continent code for Europe, not European Union membership. The EU27 supplement includes Cyprus regardless of continent tagging.

An additional 1,167 active organisations in AM, AZ, GE, KZ and TR not already qualifying are retained in an extended-geography review inventory. This is a transparent operational collection policy, not a claim to settle Europe's geographic boundaries. It preserves additional candidates instead of discarding them. The final service discovery-country configuration can include them; programme eligibility must always be checked separately.

CORDIS location filtering uses the resulting country set, which is coarser than institution-location filtering. Source country codes UK and EL are normalised to GB and GR while preserving the originals. Without this step British and Greek participants would be lost during joining.

ROR education is not equivalent to one standalone university: it can include similar institutions and separately registered bodies. CORDIS HES is also broader than universities. Do not describe either category count as verified universities. Relationships, name variants and institutional status must be inspected to consolidate parent/subunit records where appropriate; preserve historical identities for historical project evidence.

## 4. What the project corpus contains

The processed project records retain identifiers, title, acronym, objectives, dates, source-reported status, programme/funding scheme, keywords where present, update date, CORDIS URL and an indicator for European higher-education participation. Two FP7 records have no objective; their coverage is metadata-only.

Separate participation records link project ID to organisation ID, name, country, activity type, role, participation end, source-reported activity, official website where supplied and a possible ROR match. Project coordination and participation remain distinct.

ROR candidates use a unique normalised-name-plus-country match against known names/aliases. They are explicitly unverified. Ambiguity remains unmatched; there is no automatic fuzzy merge. A source's project/organisation relationship is directly retained independently of whether ROR reconciliation succeeds.

Historical context is useful for capabilities and previous collaboration, but cannot establish current staffing, available facilities, interest or open funding. Even a project labelled SIGNED may have ended: scheduled dates and source status must be shown separately. Default opportunity discovery should prioritise recent/current dated evidence, while historical project browsing remains available.

## 5. How this supports broad RAG without a huge application

1. Keep the broad university/research-organisation identity catalogue and project descriptions locally.
2. Index objectives and relevant metadata with lexical retrieval. SQLite FTS5 is available in the current environment; verify teammate support during setup. It provides a simple route to BM25 scoring without scanning all projects in Python on every request.
3. Filter by geography, entity relationship, time and user objective before presenting a small candidate set.
4. Retrieve source passages and enrich promising candidates from official university/unit pages when accessible.
5. Use OpenAlex for additional works and authors associated with candidate institutions, caching acquired records. Publications remain publications; do not invent a project link.
6. Consider OpenAIRE for complementary organisation/project/output relationships after its access test. Its [bulk guide](https://graph.openaire.eu/docs/bulk-access/) documents entity-specific and smaller exports; avoid downloading every publication/relation archive initially.

Do not embed every available document before demonstrating retrieval. Compare lexical retrieval and provider embeddings on a bounded representative evaluation set, then choose a measured expansion strategy. Expensive embedding and model calls should be directed at useful candidates rather than each registry row.

OpenAlex's [full snapshot](https://help.openalex.org/access/snapshot/) is much larger than the institution/project archives and requires substantial local storage. Filtered API access is a more appropriate first publication acquisition route for the three-day build. Do not present its total matching record count as records we downloaded.

The 20–30-document curated set from earlier plans now means inspected evaluation evidence only. Include the full candidate catalogue when testing distractors and retrieval quality; a small handpicked candidate list must not stand in for a broad-coverage benchmark.

## 6. Retained files and reproducibility

```text
researchbridge-eu/
  docs/                       # Source studies and implementation plan
  scripts/
    build_coverage_inventory.py
    check_refresh_feasibility.py
  data/
    examples/university_projects.json
    sources.json              # Provenance and archive checksums
    raw/                      # Original snapshots; excluded from Git
    processed/                # Generated inventories; excluded from Git
  reports/
    coverage_summary.json
    freshness_audit.json
    refresh_feasibility/
      local_results.json
      source_checks.json
```

Rebuild the main ROR/CORDIS inventories from the retained archives with:

```sh
python3 scripts/build_coverage_inventory.py
```

The script uses only Python's standard library. Additional audit fields in coverage_summary.json and the Luiss audit/sample enrichment files were generated during this study; rerunning the core builder regenerates the primary inventories and base counts. Raw archives and generated large data belong outside application source control; keep a source manifest and regeneration instructions rather than committing all snapshots.

Checks performed: ROR publisher MD5, unique institution IDs, unique project IDs within and across exports, participation-to-project integrity, consistent processed counts, country-code normalisation and presence of the known AI-Comp grant. Name-based ROR reconciliation is still candidate matching, not verified entity resolution. No end-to-end retrieval or agent quality claim has been tested yet.

## 7. Remaining gaps and next steps

The broad source foundation is now acquired. Next, inspect representative projects and university relationships, then build the backend retrieval index and measure latency/relevance on the actual corpus. Choose a scientific domain for rigorous evaluation without restricting broad discovery to that domain.

To increase coverage further, prioritise national funding sources and official university catalogues for projects missing from CORDIS, then OpenAIRE and targeted OpenAlex retrieval. Measure incremental unique records and usable evidence, not simply API response volume. Preserve unsuccessful or inaccessible sources as coverage gaps.

Data still cannot establish unpublished projects, complete PhD coverage, willingness, resource access or actual buyer demand. Specific lead/contact enrichment and market validation remain necessary. The HTML interface is still the final implementation task.

## 8. Freshness audit — 16 November 2026

The catalogue is a mixture of recent snapshots and historical research, not 82,813 currently active projects.

| Programme | Project-table timestamp inside retained ZIP | Latest update among retained records | Scheduled on 16 November 2026 and not CLOSED/TERMINATED |
|---|---|---|---:|
| Horizon Europe | 5 November 2026 | 4 November 2026 | 15,432 |
| Horizon 2020 | 5 November 2026 | 3 November 2026 | 1,006 |
| FP7 | 23 December 2024 | 12 September 2024 | 0 |

The 16,438 scheduled/not-closed records are candidates for current-research discovery, not independently confirmed active operations or open collaboration opportunities. Programme country/participant filters are as defined above. The ZIP file timestamp is packaging metadata, not a guarantee of when every source claim was checked.

CORDIS states that its exports are produced monthly and can differ from live pages. [Dataset documentation](https://data.europa.eu/data/datasets/cordis-eu-research-projects-under-horizon-europe-2021-2027?locale=en).

Live page spot checks showed both possibilities: [AI-Comp](https://cordis.europa.eu/project/id/101098332) displayed the same 3 January 2025 update date as the snapshot, whereas [NLAIF](https://cordis.europa.eu/project/id/101314093) displayed 7 November 2026 while its retained record carried 17 September 2026. Different timestamps establish that the snapshot cannot be assumed current; they do not establish precisely which project facts changed.

The audit also exposed an ingestion defect: malformed quote escaping in official CSV free-text fields caused the original standard CSV reader to shift some objectives/update-date fields. The builder now parses the actual quoted field boundaries, preserves embedded newlines and rejects unexpected column counts. Processed files were regenerated. All 82,813 exported project update dates were checked as datetimes, participation/project links were rechecked and project/institution totals remained unchanged. See [machine-readable audit](../reports/freshness_audit.json).

Product freshness rules: retain historical projects as historical capability evidence; prioritise scheduled, non-closed candidates for current investigation; show source update and retrieval dates separately; refresh the exact official project/unit/contact pages before treating a shortlisted connection as current. A failed refresh stays unverified. Bulk refresh should be a manual data-preparation command initially, using monthly snapshots; live provider checks remain optional under the existing replay-first scope. No automatic refresh service has been implemented.


Refresh feasibility was subsequently exercised through [live source checks and an isolated SQLite probe](refresh-feasibility.md). Production refresh, index updates and scheduling remain unimplemented.
