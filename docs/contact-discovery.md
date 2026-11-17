# Contact discovery and recipient confirmation

The backend now extracts and caches contact routes from a small registry of official pages. It uses the standard library, with no model or embedding call. This is a working bounded contact-discovery path, not a search engine for every European university or company.

## Scope and sources

`data/contact_sources.json` registers five official entry pages for four entities:

- ETH Zurich: research-group contact page and Industry Relations office fallback.
- University of Helsinki: Forest Bioeconomy, Business and Sustainability group.
- Arbonaut: commercial contacts that may route a market-feedback enquiry.
- HTGF: investment sector teams and a general contact route.

These entity IDs are local registry keys. Automatic matching to every CORDIS participant/ROR institution is not implemented. The user currently chooses a registered entity; the registry is extended manually with inspected official URLs. Research fit is established separately by the research workflow, not by finding an address. The Helsinki group is an example of an academic contact route, not an assertion that it is a suitable LiDAR-methods collaborator.

Official pages are fetched at most three per entity, with a 15-second timeout per page and a one-megabyte limit. HTML parsing reads visible text, ordinary mail links and explicitly published `ds-link` mail attributes. It does not run JavaScript, solve obfuscation, follow arbitrary links, search address brokers, infer an address from a name or submit a form. Redirects require an explicitly reviewed registry URL update. The trusted local registry acts as the allowlist; do not populate it from unreviewed model output. This is not a hardened arbitrary-URL crawling service.

Published naming templates such as `firstname.lastname@...` are discarded. A missing address remains missing. An official contact-page link is retained as a useful fallback. A form is labelled as such only when the registry identifies a form route and a form is present in the HTML; otherwise a link remains a contact page. It is never passed off as an email address.

Person/team labels and reasons are curated annotations, retained only when supporting words appear in the parsed page. Unknown roles stay null. This check is deliberately modest: it is not automated verification of identity, employment or the association between every page element. Unannotated addresses require extra user inspection. Known HR/press/marketing addresses can be excluded from particular purposes by the registry. Priority is curated, not a trained relevance score. Sector-team selection and investment-stage/geographic eligibility still need user review.

## Storage and freshness

`ContactBook` adds `contacts` and append-only `contact_checks` tables to the existing application SQLite file. It preserves the original run/message tables and schema version. Contact records contain the entity, route type, address or official link, source URL, HTML hash, excerpt and retrieval date. Suggestion views add the last check, last success, origin and freshness state. Snapshots are retained for message provenance.

A failed recheck retains earlier evidence but marks it failed/needs-recheck; it never advances the last successful check. A successful changed page removes old routes from current suggestions while retaining their historical records. A cached successful check becomes stale after 30 days. Replay evidence always requires recheck and is labelled replay, even when its input was captured recently. None of these states establishes deliverability or willingness to collaborate.

Use `discover` to check the chosen entity when preparing outreach, then inspect and confirm a current suggestion. Drafting itself does not silently perform network requests or replace an existing recipient. A caller may explicitly confirm dated/replay evidence, whose status remains in saved provenance; this is not a live-source check. A future interface must display source/status before confirmation. Alternatively, a user can enter a corrected recipient manually, with its origin labelled user-supplied.

The [safe refresh command](data-refresh.md) now reuses this bounded checking function and preserves messages. It checks the registry separately from staged catalogue publication, exposing partial outcomes. Monthly automatic invocation is not installed.

## Commands

From the repository root:

```sh
# Inspect the trusted registry; this makes no network request.
python3 scripts/contacts.py sources

# Fetch only the registered official pages for the selected entity.
python3 scripts/contacts.py discover --entity helsinki-fbbs
python3 scripts/contacts.py discover --entity arbonaut
python3 scripts/contacts.py discover --entity htgf

# List cached suggestions for the intended purpose.
python3 scripts/contacts.py suggest --entity helsinki-fbbs --purpose academic
python3 scripts/contacts.py suggest --entity arbonaut --purpose market_feedback
python3 scripts/contacts.py suggest --entity htgf --purpose investment
```

Use `--db PATH` before the subcommand to select another application database. `--sources PATH` selects a trusted local registry, not an untrusted user/model URL list. When using a custom registry with outreach, pass the same path as `outreach.py draft --contact-sources PATH`. An unknown entity returns an explicit unavailable result without a network call.

To use an email suggestion, inspect its address, entity, source and checking state. Then pass the exact printed contact ID and address:

```sh
python3 scripts/outreach.py draft \
  --run runtime/coordinated.json --verification runtime/verified.json \
  --role industry --index 0 --sender 'Demo Researcher' \
  --recipient EXACT_SUGGESTED_ADDRESS --contact-id CONTACT_ID --confirm-contact
```

A scientific proposal requires an academic-purpose contact; an industry proposal can use a market-feedback or investment contact. Investor contacts change the drafting purpose to funding-fit/commercialisation feedback, not customer-demand validation. Contact selection does not create a broad investor-matching capability or prove any particular target is appropriate. The address is not included in the hosted draft-generation payload.

The exact recipient must match the confirmed suggestion. A superseded suggestion or missing confirmation is rejected before generation. Contact evidence changed during generation is rejected before saving. Recipient corrections use manual entry or a saved edit. Repeated draft requests reuse an existing message and its original provenance; selecting a different suggestion does not silently rewrite that draft.

Saved draft metadata retains the confirmed source snapshot. Editing preserves that history; changing the recipient labels the new address user-supplied and clears approval. A subsequent source refresh does not silently change the saved message or count as user consent. The existing exact-version review, approval and separate mock-submit steps still apply. No agent has an approval or sending tool.

For contact-page/form routes, open the official link and prepare/copy reviewed text manually. The current email-draft CLI requires an email recipient; a dedicated form-draft action is not implemented. It never invents a placeholder recipient or submits a form.

## Development evidence

The five actual pages were fetched with curl, then their exact HTML was replayed through production parsing/storage. Four entities produced **15 purpose-filtered suggestions** including official page fallbacks. Nine development checks passed: a named academic contact, honest missing-email fallback, an office intermediary, company commercial contacts, investment teams, purpose exclusions and visible confirmation/recheck requirements. This is a source-inspected development sample, not a held-out benchmark.

The ETH research-group address was not exposed in the captured HTML, so the extractor retained its contact page rather than inserting an address from a search snippet. This limitation is intentional and visible. Helsinki's mail link was exposed through a custom component and is extracted directly.

**105 tests pass**, including 16 contact tests. They cover missing evidence, naming templates, malformed mail links, purpose filters, form-only routes, failed/stale checks, superseded contacts, confirmation, saved provenance and approval invalidation. One initial malformed-mailto parsing failure was fixed and retained as a regression test. No new model calls, emails or form submissions were made. Live uninterrupted Python HTTP transport was not tested in the sandbox; the seed database correctly retains replay status.

See [development report](../reports/contact_development.json) and [outreach controls](outreach.md). Raw captured pages and the local seeded database are ignored runtime artifacts. The registered sources and report are tracked so coverage and limits remain reviewable.
