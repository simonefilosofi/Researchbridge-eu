# Market profiles and project evidence

## Latest market contact research — 18 November 2026

The source-backed market snapshot now has 40 inspected profiles, 41 role-labelled email routes and one official-form fallback. A bounded website collection plus targeted research yields combined description evidence for 1,120 candidates and public email evidence for 683, including unreviewed extraction. The full 15,056-record queue distinguishes 13,037 records still needing website discovery, 822 unresolved source-site fetches, 1,157 unreviewed website observations and 40 inspected profiles with gaps. These are not completed or fully recommendation-ready profiles for the whole pool. All links remain audited against the dated academic-project rules. No dense embeddings or production market-agent integration have been added. See [research, coverage and outstanding checks](market-contact-research.md).


The four-profile pilot and its counts below describe the initial snapshot; the latest state above supersedes them.


Snapshot: 18 November 2026. This stage extends the catalogue-wide discovery database without changing the application, academic corpus, frozen V4 or existing market RAG.

## Current academic links

Every one of the 247,895 academic/private/project links was checked against the retained source catalogue, including project dates, SIGNED status, a nonempty objective, exact participant ID/name/country/type/role, and participation not marked ended. All 15,056 market candidates have at least one qualifying academic link; zero failed links or orphan candidates.

This means scheduled ongoing in a dated source snapshot, not independent confirmation of activity today. The builder rechecks links at its requested date and fails if the discovery database contains stale or invalid links. Rebuild discovery first when refreshing. Historical research examples are kept separately from the current-link table and cannot satisfy the current-project requirement.

## Fields available now

| Data | Coverage / interpretation |
|---|---|
| Source identity, names/aliases, country | All 15,056 candidates; source identities, not independently verified legal entities |
| Academic connection | All candidates; exact academic entity, source project and participant roles |
| Project descriptions | 22,555 current/historical projects, including 22,554 nonempty objectives; one retained historical project has no objective |
| Source-listed organisation websites | 2,016 candidates; historical values may be stale or conflict |
| Source-listed project contact forms | 15,056 candidates; all have a route on a qualifying current project; availability/login/delivery untested |
| Addresses and finance fields | Preserved from 78,228 source participation observations where provided; gaps remain |
| Inspected official descriptions, identity notes and remit | Initial four entities only: EURICE, Zabala Brussels, Deep Blue and KIC InnoEnergy SE |
| Public email contacts | Five role-labelled contacts across those four entities; deliverability untested, user review required |
| Sourced portfolio examples | One: InnoEnergy's ecop portfolio listing; amount, investment date and current ownership not established |

The remaining 15,052 candidates await official-site review. None has an invented description, mailbox, investor classification or mandate. The previous 149 university-page leads remain a separate discovery layer; their counts are not added to these as verified unique entities.

The four official-source profiles are an initial evidence pilot, not a completed 200-profile market set or evaluated recommendation system. Sources and aliases were inspected by the assistant, not independently certified. Each retains explicit gaps and requires a contact recheck before outreach. A general inbox is distinguished from a research contact and a regional office; jobs, privacy and press inboxes are not substituted for collaboration routes. The investor's startup application instructions take precedence over a general office address.

## Research participation, customer work and investment are different

Project participation establishes source-listed research experience. A whole-project objective does not establish that one participant supplies every capability mentioned. Source EC contribution, net contribution and cost fields describe reported project funding/costs; they do not measure investment into a startup, cheque size, capacity to invest or present funding availability. Source addresses do not define operating or investment eligibility.

Company case studies, commercial deployments, self-reported portfolio listings and explicit investment announcements require their own evidence types. Record project/company name, problem, technology/application, dates, role, relationship type and source. Retain amount/stage/geography only when explicitly supported. The ecop example is labelled self-reported portfolio company rather than a dated investment transaction. Group brands, legal subsidiaries and similarly named companies remain distinct; source-profile identity notes record this.

## Database and provenance

`runtime/market_profiles.db` is a separate ignored SQLite snapshot. It retains the original discovery tables and adds:

- `project_descriptions`: full source objectives, keywords, titles, dates, status, URL and update timestamp.
- `source_observations`: organisation/project identity, role, ended flag, source-listed website and portal form, address and finance fields, source archive name and hash of the exact CSV row.
- `entity_profiles`: review status and structured official-source profile, with typed contacts/portfolio and explicit unknowns.
- `evidence_sources`: inspected URL, short retained excerpt, observation time, summary, archived HTML path and content hash.
- `market_passages`: an FTS5 lexical staging index of shared project objectives, reviewed entity descriptions/remits and portfolio examples. It is not a deployed semantic index.

Original raw CORDIS archives are reused; their hashes are in `data/market/profile_enrichment_snapshot.json`. The manifest also pins input databases, review registry and output database. Raw websites are archived under ignored `runtime/market_research/raw/`. Public professional contacts are kept as metadata, not embedded as semantic matching features. No sites from unreviewed source URLs are fetched automatically.

## Market-side RAG design

Use separate retrieval units for (1) official entity description/services/remit, (2) individual research-project experience, and (3) individual portfolio or customer examples. Shared objectives are stored once and joined to candidates via participation records. Never concatenate an organisation's entire history into one giant vector.

Retain source IDs, entity ID, academic/project links, evidence type, dates, review state, entity role, geographic remit and contacts as metadata. Dense similarity identifies relevant text; explicit filters and evidence checks determine purpose, mandate and eligibility. An investment recommendation requires direct investment-remit evidence, not company name, PRC classification or similar research projects. An entity already connected to a university can be a possible route; no introduction is guaranteed.

The current snapshot contains 22,563 FTS passages (22,554 project objectives, eight reviewed profile fields, one portfolio example). Zero dense embeddings were created, and the production agent still uses its existing 25 industry notes. Before new dense indexing: expand the reviewed set, define market test cases with relevant and misleading candidates, freeze the same provider embedding configuration used by the project, and compare BM25 with dense/hybrid retrieval on fresh topic/purpose cases. Scope retrieval to current-linked candidates, while exposing historical experience as historical. No course accuracy claim follows from the new coverage counts.

## Rebuild

```sh
python3 scripts/enrich_market_profiles.py --reviews data/market/reviewed_entity_profiles.json --db runtime/market_profiles.db --report reports/market_profile_enrichment.json
python3 -m unittest tests.test_market_enrichment
```

Use a new output path for every refresh; an existing target is refused. Source databases are read-only. No server restart is required because this stage does not change the application. No automatic refresh job, real delivery, unrestricted crawl or paid API operation was added.

## Remaining collection work

Prioritise the five supported themes and spread the review across academic institutions. The source pool of 15,056 is discovery coverage; it does not replace the target of at least 200 reviewed profiles. For each candidate retained for recommendations, inspect official identity and relevant services, operating/investing regions, purpose/stage, public professional contact or honest form fallback, and portfolio/case-study evidence where relevant. Keep missing data explicit, preserve rejected/ambiguous identity matches, and recheck routes before approved mock outreach. Review the first 40–50 to exercise backend ranking, then continue to the target. Emails will not be public for every entity: an official relevant form is preferable to guessing a mailbox.

Verification: all 234 offline tests pass, including stale/ended-link rejection, Greek/UK country-code mapping, ungrounded-email rejection and research-versus-investment separation. Input/output and ten official-source archive hashes were checked. All 36 frozen V4 code hashes remain unchanged. Results: `reports/market_profile_checks.json`. New API cost: $0.
