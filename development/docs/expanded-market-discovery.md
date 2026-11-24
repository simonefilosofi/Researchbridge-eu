# Expanded market discovery

## What changed

The portal now searches the complete retained market catalogue, rather than only the initial 28 inspected organisation descriptions. This is a separate expanded data variant; the frozen V4 benchmark, sources and results remain unchanged. Its quality must be evaluated separately.

The catalogue contains 15,056 CORDIS private-participant source records. These are source PIC/name/country identities, not independently verified unique legal entities. Aliases and subsidiaries may overlap. Each retained record has exact project links and academic co-participants; these show consortium membership, not a separate university partnership agreement.

## Evidence levels

1. **Reviewed description:** the original 28 profiles retain their prior inspection and contact provenance.
2. **Automatically checked website description:** cached website content passes archive-hash, URL, name/domain/declared-owner and description-quality checks. These checks are not a human review, independent legal identity verification, or confirmation that a parent-company description applies to the exact subsidiary.
3. **Project participation only:** the organisation is searchable through its documented consortium projects. The full project objective describes consortium work; it does not establish the individual participant's methods, assets, products or investor role. These results always remain exploratory, including after model assessment.

The final counts and build exclusions are in [the snapshot](../data/market/expanded_matching_snapshot.json). Every record is retained in the audit export, including the twelve identities explicitly held by the earlier review. Their website descriptions are not promoted automatically.

## Retrieval and reasoning

The SQLite FTS5 index has one passage per organisation description plus one per organisation/project relationship. BM25 retrieves lexical candidates. A separate quota for description hits prevents repeated consortium objectives from suppressing organisation-level evidence. Results are deduplicated by source ID, retain matched sources and up to two matching project references, and disclose their evidence level.

Live portal discovery combines this retrieval with the existing market investigator's grounded reasoning. Local preview performs retrieval only. Funding filtering requires an explicitly reviewed investor classification; general companies, advisers, project grant recipients and unknown organisations are not promoted to investors. No new market dense embeddings or fine-tuning were performed by this expansion. Multilingual vocabulary and lexical-only retrieval remain limitations.

The detail popup exposes source links, evidence level, identity caveats, selected consortium projects and their academic participants. Sharing a project is useful relationship evidence; current activity, availability, formal agreements and willingness to collaborate still require confirmation.

## Contacts and email

Automatically added email routes must be published in the retained HTML (including supported encoded mail links), use a generic organisational mailbox, have a domain consistent with the selected site, and avoid privacy, recruitment, press, union and unrelated contact contexts. They remain general routing suggestions, not verified research/investment contacts. Deliverability has not been tested. Previously inspected contact records retain their original role labels.

Records without a suitable email retain a source page for further contact research. A CORDIS consortium page is explicitly not a company-specific contact route. No email address is guessed. A project-only record without email cannot generate a prefilled email draft; the user must identify and review an appropriate route.

Drafting receives the source evidence and its scope, and must not attribute a whole consortium's capabilities to an individual organisation. The existing recipient/message review and email-app handoff remain mandatory. This expansion creates no recipient approvals and sends no messages.

## Reproduction

The portable exports are compressed JSONL, independent of ignored downloaded-page caches:

- `expanded_matching_entities.jsonl.gz`: all retained organisation records, evidence levels, contact metadata and project relationships.
- `expanded_matching_sources.jsonl.gz`: selected source URLs, excerpts, dates and retained archive hashes where available.
- `expanded_matching_passages.jsonl.gz`: source-linked project passages used for retrieval.
- `expanded_matching_audit.jsonl.gz`: selection state and outstanding identity/contact gaps for every source record.
- `expanded_matching_snapshot.json`: counts, dated scope and policy.

Restore the derived SQLite index without API calls:

```sh
python3 scripts/expand_market_corpus.py restore
```

The portal restores it on first search when the exports exist but its derived database is missing. Startup/status do not require paid calls.

Inspect retrieval directly:

```sh
python3 scripts/expand_market_corpus.py search --query "industrial heat pump monitoring sensors"
```

Re-extract from existing research caches after a separately performed source refresh:

```sh
python3 scripts/expand_market_corpus.py build
```

`build` does not crawl the web or silently refresh source observations. Its `as_of` date rechecks scheduled project dates and participation flags against the retained catalogue; this is not confirmation of live activity. The current underlying market collection is dated 18 November 2026. A monthly source refresh should rerun collection/enrichment and then rebuild; a scheduled automatic refresh of this new variant is not implemented by this change.

## Evaluation boundary

Engineering checks cover all-record retention, source-reference integrity, source-only qualification limits, investor filtering, identity holds, email gates, export restoration, local discovery and editable template drafting. These are not relevance or business-outcome accuracy scores. The expanded catalogue needs fresh labelled market-matching cases and source-based grading before making performance claims. No customer demand, investor willingness or actual market validation is implied by a match.


### Updated recommendation rule — 21 November 2026

At the user’s request, suggested market profiles must have **both an organisation-level description and a sourced email route**. The eligible pool is **1,366 profiles: 28 reviewed descriptions and 1,338 automatically checked website descriptions**. All 15,056 records remain stored, but project-only leads and profiles without email are excluded before retrieval ranking and again before publication. The pool size is not a relevance score or independent verification of the email recipient; user review remains mandatory.
