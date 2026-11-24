# Market research: complete remaining-name search pass

Snapshot: 18 November 2026. This continues the first collection; it does not replace its archived reports or mark the market database complete.

## What was searched

All 15,016 candidate records outside the 40 previously inspected profiles received a web-search attempt using their source organisation name and country. All 1,256 records affected by an earlier temporary search-service failure were successfully retried. No candidate is now classified as never searched or previously unreviewed without a search attempt.

Search queries were issued in groups of four. Returned source titles and URLs were associated with candidate records using lexical overlap, retained as leads and never treated as legal identity verification. A grouped search can return no candidate-specific source even though that name was queried; 2,759 records have that outcome. The exact queries, times, source links and uncertainty are preserved in `data/market/named_search_leads.jsonl.gz` and ignored runtime response ledgers.

A conservative planner selected 9,701 potential website URLs associated with 6,403 candidate records, using an organisation-name token in the host and excluding obvious directories, social networks and non-HTML documents. This filter misses some legitimate rebrands, parent companies and unfamiliar domains; it is not evidence that unmatched entities have no website. Source-listed websites from the earlier collection remain a separate origin.

The named-site collection attempted 24,870 URLs across initial sites and bounded same-host contact/about/redirect follow-ups. It retained 22,066 usable HTML pages and 22,586 candidate/page observation rows. It includes unsuccessful requests and unavailable pages. No browser login, private contact access, SMTP test or real outreach occurred.

## Consolidated coverage

| Measure | Candidate records |
|---|---:|
| Full source-linked discovery pool | 15,056 |
| Remaining names searched this pass | 15,016 |
| Previously inspected profiles | 40 |
| Description leads, union of both website collections and inspected profiles | 5,705 |
| Public email leads, same union | 5,017 |
| Both description and email leads | 4,619 |
| Description not established | 9,351 |
| Public email not established | 10,039 |

These are source identity records, not independently verified unique companies. The combined collection contains 23,279 distinct published email strings; that is not a count of approved recipients, unique people, verified mailboxes or suitable collaboration contacts. Most evidence is automatically extracted and remains unreviewed. Individually inspected coverage remains 40 profiles, 41 role-labelled emails and one official-form route. No automatic recommendation-ready profiles were added.

## Every record has an explicit research state

| State | Records |
|---|---:|
| Website evidence retained; identity and contact-purpose review pending | 6,430 |
| Named search performed; no checked company site established | 7,986 |
| Candidate site lead exists; usable fetch unresolved | 600 |
| Individually inspected profile, with explicit gaps | 40 |

Missing means not established in the checked sources. It does not prove that an email, website or business description does not exist. Some organisations use contact forms, publish only project routes, have renamed or merged, or cannot be matched reliably to a legal source record. It would be false to say every requested email and company description has been found. No missing field was completed using a guessed address or an invented biography.

All 15,056 candidates retain their CORDIS source-listed contact form on at least one qualifying current academic project. Those portal routes are a fallback, not verified email addresses; availability, authentication and delivery remain untested. Research participation does not establish an investor mandate, willingness to collaborate or market validation.

## Evidence and controls

Both source-listed and named-search website observations retain URL, title, retrieval time, archive path, raw HTML hash, self-reported description/visible paragraph, email context, excluded addresses and pending identity status. The parser normalises explicitly published `(at)`/`[dot]` addresses and public page-encoded email representations; it does not infer mailbox formats from a person's name. Normalisation does not establish role, identity or deliverability.

Contacts remain separate from semantic descriptions. Unreviewed websites and emails are not integrated into the production RAG, approved as recipients or automatically sent messages. Missing remit, role, operating geography, portfolio transactions and legal-entity checks remain explicit. The investor/customer/research relationship distinction is unchanged. Only the existing inspected subset has source-labelled outreach roles, and even those require user review and a contact recheck.

The original scheduled-current academic-link conditions were re-audited: 247,895 links checked, zero failures and no orphan candidate. Current means SIGNED status, snapshot date within source project dates, nonempty objective, exact source participation and no ended flag. It is not live confirmation of ongoing activity.

## Saved files

- `data/market/enrichment_queue_v2.jsonl.gz`: one detailed research record per candidate, with source URLs, description leads, email leads/context, gaps, current-project count and approval=false.
- `data/market/named_search_leads.jsonl.gz`: per-candidate named-search evidence; search results are not official-site endorsements.
- `reports/market_contact_description_coverage_v2.json`: consolidated counts and remaining unknowns.
- `reports/market_discovered_collection.json` and `market_source_web_collection_v2.json`: separate collection counts, preventing accidental addition of overlapping candidates.
- `reports/market_research_checks_v2.json`: academic link, queue, integrity and provenance checks.
- `data/market/research_snapshot_v2.json`: source, code, output and final-job hashes.
- Ignored `runtime/market_discovered_evidence.db`: newly discovered-site observations.
- Ignored `runtime/market_source_web_evidence_v2.db`: earlier source-listed pages reprocessed with explicit email normalisation.
- Ignored `runtime/market_research/discovery/` and `discovered/`: raw search ledgers, job lists, response metadata and HTML archives.

The V1 queue/reports and their snapshot hashes are preserved. The source catalogue, reviewed-profile registry, existing market profile database, academic embeddings and evaluated V4 code are unchanged. New model API requests, dense embeddings and real messages: zero. No research process is left running when delivery finishes.

## Reproduce and use

`plan_market_discovery_fetch.py` plans potential website jobs from retained search results; `collect_market_web_evidence.py` performs resumable bounded downloads, follows and compiles; `consolidate_market_research.py` reconciles collections and refuses to count a service failure as a completed search. Search discovery itself used the assistant web-search tool, not a newly installed unattended search-provider connection.

```sh
python3 scripts/plan_market_discovery_fetch.py --root runtime/market_research --old-jobs runtime/market_research/bulk/jobs_all.json --output runtime/market_research/discovered/jobs_next.json
python3 scripts/consolidate_market_research.py --source-web runtime/market_source_web_evidence_v2.db --discovered-web runtime/market_discovered_evidence.db --discovery runtime/market_research/discovery --jobs runtime/market_research/discovered/jobs_final_round2.json --output runtime/market_research/reconciliation_next
python3 -m unittest tests.test_market_web_evidence tests.test_market_discovery tests.test_market_consolidation
```

Next work is source/identity/contact-purpose review and the target of at least 200 reviewed market profiles, followed by market retrieval and evaluation. The enlarged lead pool does not establish that target is already complete. Records without a reliable public email keep their sourced form/page route or a missing-field explanation; they must not be presented as successful email discoveries.

Verification: all 248 offline tests pass. Integrity checks passed for both new SQLite collections, every one of the 15,056 queue records, and 25,711 observation-row archive hashes representing 25,108 distinct HTML files. All 36 frozen V4 code hashes remain unchanged.
