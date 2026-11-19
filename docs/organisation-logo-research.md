# Organisation logo research

Updated 19 November 2026. No model calls, emails, commits or publication were used for this collection.

## Verified curated coverage

All **54 curated discovery organisations** now have full logos from official pages: **26 academic institutions and 28 selected market entities**. These selected files were visually checked. They are logos/wordmarks or named institutional seals, not website favicons. The inspected manifest records entity identifiers, official page and asset URLs, file hashes, background requirements and relevant source usage notes.

Four further universities found during real retrieval were inspected: Stuttgart, Hellenic Mediterranean University, Southern Denmark and Brunel. There are now **58 inspected organisations** in total, binding to **92 retained CORDIS/ROR source records**. The difference is overlapping source identities, not additional organisations. An institutional logo identifies an institution; it does not establish that every project participant is a separate lab with its own logo.

## Broader database coverage

The catalogue audit covers **28,537 source records** and **16,402 website hosts**. It includes the 7,595 CORDIS academic records, 15,056 CORDIS market records and 5,887 retained ROR education records, with one shared CORDIS ID combined. These are **not 28,537 unique organisations**; the two registries overlap.

| Status | Source records | Meaning |
|---|---:|---|
| `official_logo_inspected` | 92 | Exact inspected profiles, with visually checked full logos |
| `source_linked_logo_candidate` | 3,538 | Brand image from a source-associated website header; not independently visually verified |
| `website_icon_only` | 5,213 | Website icon available; not counted as a full logo |
| `identity_review_needed` | 6,092 | Downloaded image evidence exists, but website identity or image selection needs review |
| `no_usable_asset` | 2,315 | A site is known, but no usable eligible image was obtained |
| `no_source_website` | 11,287 | No source website is recorded; an inspected override may cover other records without a website |

In total, 9,321 records have full-logo candidates or inspected logos; 14,935 have some downloaded image evidence. These numbers also contain source overlap. **The full database does not yet have verified logos for every organisation.**

Additional name searches for 3,274 academic records produced results for 458; 2,816 requests were rate limited. A rate-limited request is retained as pending, never as completed research. Existing market-name research remains in the market discovery ledgers. Search results alone do not verify an official domain.

## Files

- `data/organisation_logos.jsonl.gz`: one structured record per retained source identity, including aliases, countries, website associations, image evidence, review status and any selected display asset.
- `data/inspected_organisation_logos.json`: the 58 inspected profiles and their official sources, selected local files, hashes and contrast requirements.
- `data/organisation_logo_search.jsonl.gz`: academic query outcomes and result links; rate-limited queries can be retried without losing their identities.
- `reports/organisation_logo_coverage.json`: machine-readable counts and limitations.
- `web/assets/organisations/`: 7,861 deduplicated display files, approximately 147 MB. Only selected assets are published in this local directory. These files must accompany the registry when sharing the application.
- `runtime/logo_research/`: ignored raw pages, downloaded images, transfer metadata, source plan, candidate options and inspected originals. This local collection cache is approximately 2 GB and must not be committed.
- `scripts/organisation_logos.py`: standard-library preparation, extraction, safe image checking, collection plans, registry compilation and exact identity lookup.

The older `web/assets/logos/` and `web/assets/credits.json` retain the previous favicon collection. The portal now resolves its organisation images through the new registry; the old collection is not evidence of full-logo coverage.

## Selection and display rules

1. Prefer exact CORDIS source IDs. Name/country lookup accepts only unambiguous image identity across matching aliases. A missing exact ID does not silently fall back to a similarly named institution.
2. Official inspected overrides take precedence. White/inverse logos use a dark tile. Logo geometry is preserved; four inspected SVGs had only external DTD declarations removed for safe local serving. Original and served hashes remain distinct.
3. Automated extraction considers header/home-link brand images, excludes explicit partner/sponsor/client/payment assets and penalises footer images. A source-linked automatic logo needs a score of at least 100 to become a display candidate. Lower-confidence images remain research evidence.
4. Website icons are typed and labelled separately. Five image hashes repeated across at least twelve different hosts were quarantined as possible generic/platform placeholders. This is a conservative heuristic, not an exhaustive placeholder detector.
5. Name-discovered websites and ROR association candidates never gain display eligibility merely because a download succeeded. They require identity review. Logo collection does not promote market organisations into the 28-profile recommendation corpus.
6. Accept only complete HTTP 200 transfers and recognised image signatures. SVGs reject active content, external references and entities; a simple external SVG doctype can be removed without resolving it. Raster signatures are checked, but the bulk collection is not a full visual/decoder review. Broken images retain initials in the browser.
7. Administrative transfers use bounded public HTTP(S) URLs, no embedded credentials or nonstandard ports, and no automatic redirect following. Follow-up redirects are limited to the same hostname, plus the explicit Google favicon-to-gstatic path. The collector is not a public user-controlled URL-fetch endpoint.

Official publication of a logo establishes provenance, not a blanket reuse licence or endorsement. Source-specific notes are preserved in the inspected manifest.

## Resume and refresh

Run from the project root with the existing source databases and processed CORDIS/ROR files available. The retained local cache already contains the current plan and inspected originals.

```sh
python3 scripts/organisation_logos.py assets --root runtime/logo_research
python3 scripts/organisation_logos.py curl-config --kind asset --root runtime/logo_research
curl -fsSL --parallel --parallel-max 24 --config runtime/logo_research/asset.curl
python3 scripts/organisation_logos.py compile --root runtime/logo_research
```

Inspect the reported transfer count before running curl: an empty config is not a collection job. `curl-config --kind page` generates missing website requests; `--kind redirect` uses redirects identified by `assets`; `--kind asset_redirect` follows the restricted asset redirects; `--kind asset_retry` retries incomplete HTTP 200 transfers. Curl may exit nonzero for individual failures; inspect the retained metadata rather than treating the last exit code as coverage.

`prepare --root runtime/logo_research` rebuilds the source-site plan when the underlying catalogue changes. It does not rerun internet name searches or approve their results. Retry pending name queries separately, verify the official identity, then add exact reviewed overrides. Archived `named_site_identity_pending` images remain ineligible until that review occurs.

## Verification

The portal uses exact source IDs or conservative name/country matching, serves only local validated asset paths, preserves initials on image errors and distinguishes icons from logos. New tests cover header/partner selection, unsafe SVG/HTML responses, URL gates, alias ambiguity, missing registries and external-doctype removal. Existing email review and send-handoff protections are unchanged. Browser visual verification of the finished portal still requires a normal local browser session and a restarted server.

Final automated checks: 267 Python tests and 15 frontend contract checks passed. The real local BM25 smoke returned 14 matches and all 14 resolved to inspected full logos; every selected asset file exists. All 36 frozen V4 core hashes remain unchanged. This is a functional integration check, not a relevance or browser-rendering evaluation.
