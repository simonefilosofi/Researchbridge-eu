# University-linked market discovery

First pass: 18 November 2026. The user explicitly prioritised market entities with documented university connections. We searched official institutional/unit sources for all ten entries in the ENGAGE.EU registry, including St.Gallen's separately recorded associated-partner status.

**149 relationship leads / 146 distinct published labels / 10 university entries / 13 official source pages.** These are source-documented links, not 146 deduplicated legal entities, active research contracts or recommendation-ready market profiles. Multiple spellings, groups, regional firms and brand names remain unresolved. **Zero profiles from this first pass count toward the target of 200 reviewed market profiles yet.**

| University entry | Relationship leads | Main scope retained |
|---|---:|---|
| Luiss | 30 | Friends association membership; CISS listed partners |
| Mannheim | 24 | InES listed industrial collaboration |
| NHH | 4 | DIG research-centre partners named in a 2026 event |
| Tilburg | 17 | Climate/energy, inclusive labour-market and people-management centres; 2023 evidence |
| UNWE | 1 | Announced Deloitte Bulgaria cooperation memorandum, 2024 |
| Toulouse Capitole | 2 | TSM framework agreements announced in November 2026 |
| WU Vienna | 3 | Master Class CEE teaching/programme partnerships, 2026–27 |
| Hanken | 24 | Partner-programme and branding categories |
| Ramon Llull, through Esade | 24 | Esade Foundation assembly membership; parent-school identity separately sourced |
| St.Gallen | 20 | ITEM institute research-and-education cooperation disclosure |

## Concrete evidence examples

- [NHH DIG](https://www.nhh.no/en/calendar/2026/february/dig-roundtable-responsible-ai-in-norwegian-practice--insights-from-industry-leaders/) identifies Telenor, Gjensidige, KPMG and Equinor as partners in a dated research-event account. That supports a DIG connection, not an offer to collaborate with every NHH researcher.
- [Toulouse Capitole](https://www.ut-capitole.fr/accueil/formations/politique-de-formation/reseaux-et-conventions-academiques/tsm-renforce-ses-liens-avec-les-entreprises-a-travers-deux-partenariats-avec-les-laboratoires-pierre-fabre-et-decathlon) reports TSM agreements with Laboratoires Pierre Fabre and DECATHLON, signed on 12 October and 3 November 2026 respectively, with a three-academic-year term from 2026–27. Preserve the school scope and the distinction between teaching/recruitment and prospective research.
- [St.Gallen ITEM](https://item.unisg.ch/collaborations/) discloses research/education cooperation including Bosch, Hoval, Siemens and other named organisations or affiliated group entities. This is a promising source for industrial profiles; exact counterparties and appropriate contacts remain to be established.
- [Hanken](https://www.hanken.fi/en/external-cooperation/partner-programme) publishes programme/branding partners and `corporaterelations@hanken.fi` for partnership enquiries. That is a university intermediary route, not a direct company contact or a guaranteed introduction. Programme benefits do not prove completed research with each listed member.
- [UNWE](https://www.unwe.bg/en/news/29802/memorandum-of-cooperation-with-deloitte-bulgaria.html) announces a March 2024 memorandum with Deloitte Bulgaria concerning joint initiatives, lectures, internships and master classes. Its current duration is not established by the news item.
- [Esade's assembly](https://www.esade.edu/en/about-us/people/corporate-governance/board-of-trustees) lists legal-entity members. [Esade's institutional page](https://www.esade.edu/en/about-us/who-we-are) establishes its Ramon Llull relationship. Store the link through that school/foundation, without claiming an agreement covering every Ramon Llull institution.

All retained source URLs, dates, relation types and per-label unit scopes are in [the relationship leads](../data/market/university_partner_leads.json) and [source registry](../data/market/university_partner_sources.json). [Counts and explicit limitations](../reports/university_market_partner_discovery.json) are machine-readable.

## How this changes matching

University-linked discovery is the first collection route, then market-entity profile enrichment. A match requires the user's actual institution; a source university is never inferred as their affiliation. Keep unit-level scope and relationship type. A research partnership, programme sponsorship, foundation membership, branding link and consortium co-participation must not receive the same interpretation.

Record the exact institution/unit, company label, documented relationship, source, source date, any stated term and a current-status caveat. Dated news is historical evidence unless current continuation is established. An undated current-looking list is not proof of a live contract. A partnership can provide a possible route to an introduction; it does not establish topic fit, current interest, investment mandate or willingness to introduce.

No ranker, application database or embedding index was changed in this pass. Candidate profiles still need verified legal identity, current website, thematic and stage fit, European operating/investment remit and appropriate public company contact routes. This work seeds the wider 200-profile collection; it does not fulfil that target on its own.

## Capture and checks

Eight pages have direct HTTP HTML archives with hashes; five were inspected through the official-source web reader after direct HTTP capture failed. Those five are explicitly labelled snapshot-only, with no invented raw-HTML hash or successful-live-fetch claim. Small factual observations are retained for every source; their hashes cover our observations rather than pretending to hash publisher pages. Archives are ignored local files under `runtime/market_research/`.

Checks confirm unique link IDs, registered source references, valid institutional IDs and no recommendation-ready flags for unreviewed profiles. Existing frozen results remain unchanged. No model API calls, messages or commits occurred. The source list is an initial selection, not an exhaustive inventory of any university's partnerships.
