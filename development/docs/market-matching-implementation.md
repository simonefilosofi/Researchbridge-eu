# Market entity matching implementation

## Implemented revision — 22 November 2026

The live workflow recommends from 1,351 company descriptions with sourced email routes (28 reviewed, 1,323 automatically checked), after excluding 15 boilerplate descriptions while retaining the original records. Organisation-only BM25 + embeddings, country/investor filters, explicit fit selection and independent verification are implemented. Mini plans the market need and summarises only the user's research; code inserts sourced organisation evidence, a conditional fit question and the public routing recipient. The human reviews the exact message before email-app handoff. The output is one best market introduction; broader catalogue records remain stored.

The confirmatory benchmark reached 10/10 on fresh final cases after 8/10 development; prior selected V2 final remains 7/10. See [complete evidence and limitations](market-benchmark-v3-results.md). Earlier counts and planned phases below are historical. Business validation still requires stakeholder responses.

## Current expansion — 21 November 2026

The portal now uses a separate whole-catalogue BM25 index with explicit reviewed-description, automatically checked website-description and project-only evidence levels. All 15,056 retained market source records are searchable; they are not all verified partners or contact-ready profiles. The strict 28-profile corpus and frozen V4 benchmark remain unchanged. See [implementation, contact controls, reproduction and limits](expanded-market-discovery.md) and [current exact counts](../data/market/expanded_matching_snapshot.json). Earlier sections below record prior milestones.

## Latest market corpus gate — 18 November 2026

Description quality and identity review determine matching eligibility; email availability only determines contact readiness. Keep all 5,705 description candidates, including 1,086 without email. Preserve 398 email-only records in enrichment and exclude them from retrieval. The first selected corpus has 28 inspected descriptions; 12 inspected identities and 5,665 other description leads remain pending. Three contact states support reviewed email, an official page/form, or further contact research. Emails are metadata outside passage text, no recipient is approved automatically, and no new dense embeddings or production integration were added. See [selection policy, data files and verification](market-corpus-selection.md).


## Latest full remaining-name research pass — 18 November 2026

All 15,016 records outside the existing 40 inspected profiles received a named web-search attempt; 1,256 temporary search failures were retried. Consolidation now yields description leads for 5,705 candidate records and public email leads for 5,017. This includes unreviewed website matches; inspected coverage remains 40 profiles. Public emails remain unestablished for 10,039 records and descriptions for 9,351, with every gap retained. All candidates keep the source-listed current-project portal form fallback. No guessed emails, automatic approvals, new embeddings, production RAG integration or real sending were added. See [method, final counts, full queue and limitations](market-contact-research-v2.md).


## Latest market contact research — 18 November 2026

The source-backed market snapshot now has 40 inspected profiles, 41 role-labelled email routes and one official-form fallback. A bounded website collection plus targeted research yields combined description evidence for 1,120 candidates and public email evidence for 683, including unreviewed extraction. The full 15,056-record queue distinguishes 13,037 records still needing website discovery, 822 unresolved source-site fetches, 1,157 unreviewed website observations and 40 inspected profiles with gaps. These are not completed or fully recommendation-ready profiles for the whole pool. All links remain audited against the dated academic-project rules. No dense embeddings or production market-agent integration have been added. See [research, coverage and outstanding checks](market-contact-research.md).


## Current-link audit and profile evidence — 18 November 2026

All 15,056 candidates pass a source-catalogue audit of current academic project links (247,895 links; zero failures, as-of date rules rather than live activity confirmation). A separate market-profile snapshot now recovers source websites for 2,016 candidates, project contact forms for 15,056, and 22,555 current/historical project descriptions. An initial four-entity official-site pilot adds five role-labelled public email routes and one typed portfolio example; the remaining 15,052 await official-site review. Research participation and EU grant fields are never classified as equity investment. The source pool exceeds the earlier discovery target, but the reviewed-profile target remains open. New passages are staged in FTS5; no dense embeddings or application integration have been added. See [fields, evidence types, RAG design and remaining gates](market-profile-enrichment.md).


## Catalogue-wide partnership discovery — 18 November 2026

Scope includes all retained university and research-institute records, not only ENGAGE.EU. A separate CORDIS discovery database now retains 7,595 academic source records; 3,856 have private-sector co-participants, yielding 15,056 private candidates across 5,548 scheduled projects. These source IDs are not independently verified legal entities. Co-participation is a typed consortium relationship, not a bilateral agreement or verified market fit. Historical-only academics remain in the directory with zero scheduled links. Official-source identity, remit and contact enrichment is still required; these leads add zero recommendation-ready profiles. The 149 university-page leads remain separate. See [scope, commands, counts and limits](catalogue-market-links.md).


Agreed product direction, 18 November 2026. **Status: discovery collection underway; recommendation-ready profile enrichment and matching remain planned.** Existing market RAG has 25 embedded notes from 16 sources across five bounded themes. That evidence supports application hypotheses but does not provide broad company, investor, angel or consultant matching. The academic catalogue and evaluated variants remain separate and unchanged.

## Outcome

Given a researcher’s work, institution and purpose, provide a small sourced shortlist of relevant European market entities, explain the fit and limitations, identify an appropriate public professional contact route, and prepare editable outreach. The user reviews the exact recipient/message and explicitly approves a version; submission remains mock-only. External responses are evidence for later market validation, not something the system fabricates.

Contact purposes differ: companies for needs/pilots/partnerships; investors and angels for investment/commercialisation fit; consultants/domain experts for feasibility, regulation or market-entry advice; technology-transfer intermediaries for licensing, partnership structuring and potential introductions. Investor interest is not customer-demand validation.

## Phase 1 — collect a broad auditable market registry

Target **at least 200 reviewed, recommendation-ready European market profiles**, starting from a broader discovery pool of roughly **400–600 candidates**. These are collection targets, not existing coverage or guaranteed availability. The first 40–50 reviewed profiles can exercise backend matching while collection continues; that engineering subset is not the final coverage target.

Indicative initial distribution:

| Primary entity category | Reviewed-profile target |
|---|---:|
| Companies and potential industrial partners | 90 |
| Venture-capital, seed and specialist investment funds | 50 |
| Angel groups/networks | 20 |
| Consultants and specialist advisory firms | 25 |
| Technology-transfer and commercialisation intermediaries | 15 |
| Total | 200 |

Include individual angels when their professional focus and public business contact route can be established; report individuals separately from networks. The category targets guide collection and can shift according to relevant evidence; do not force investor coverage into an unsuitable topic. Deduplicate organisations, brand aliases and branches. Distinct funds require distinct documented mandates and a manager relationship; listing the same organisation under several themes does not create extra entities.

Cover the five currently supported themes: heat pumps, forest inventory, hybrid-work/HR workflows, research commercialisation and science-policy brokerage. Profiles may have multiple topics. Report topic, geography, entity type, stage and evidence completeness separately. Seek documented ENGAGE.EU and other university connections where available; an institution link is not mandatory, and unknown relationships remain not established.

A recommendation-ready profile needs verified identity and official website, retained evidence for its relevant topic/role, sourced operating or investment remit where material, and an appropriate public professional contact route or official-page/form fallback. Other fields may remain explicitly unknown; a discovered name or directory listing alone does not count as a reviewed profile. Preserve candidates with incomplete checks as discovered/pending rather than quietly presenting them as ready.

**University partners are a collection priority.** Start with official partner lists and agreement announcements for ENGAGE.EU institutions, then broaden to other European universities. Retain exact unit scope, relationship type, date and evidence; do not equate sponsorship, membership or course partnerships with research cooperation. The [first discovery pass](university-market-partners.md) records 149 relationship leads across all ten registry entries; identity, topic/remit and contact enrichment remain pending, so these are not yet part of the 200 reviewed profiles.

Research official company/fund/advisory pages, documented portfolios and mandates, and official university/technology-transfer partnership announcements. Third-party directories may identify candidates; recommendations need retained evidence with clear provenance. Reuse the existing notes where appropriate, but do not treat their organisation mentions as complete matching profiles.

Retain concise factual paraphrases with exact source passages/URLs, retrieval dates and a source hash. Treat commercial performance statements as self-reports. A web agent may discover leads, but only inspected sources enter the first curated registry. This first version does not implement unrestricted autonomous crawling.

Minimal records, initially curated JSON and then indexed using standard-library SQLite:

- **Entity:** stable ID, legal/display name, type, website, topic/application descriptions and source references.
- **Remit:** headquarters location separately from operating/investment regions, supported partnership purpose, investment/commercialisation stage when explicitly stated, with unknowns retained.
- **University link:** exact institution identity, relationship type, evidence, dates and current/historical/unknown status. Consortium co-participation is labelled as such; it does not automatically establish a formal commercial agreement.
- **Contact route:** named public professional/team contact or official form/page, role, purpose, source and last-check state. No inferred email addresses, private-person enrichment or deliverability claims.
- **Evidence:** source URL, retained text, source kind, date, hash and which field it supports. Every material matching field must have provenance or be unknown.

Reuse existing identity/contact infrastructure and source-check history. Keep expanded market records separate from frozen V4 registries/results. No ORM, vector database service or graph database is required.

**Gate:** registry passes schema/provenance checks; distinct discovered/pending/reviewed counts and explicit gaps are reported; every recommendation-ready profile has inspected official-source evidence and a usable public route. The overall collection target is at least 200 reviewed profiles; the first 40–50 support engineering checks while collection continues.

## Phase 2 — retrieve and rank candidates

Input includes research summary, contact purpose, user-supplied institution, geographic preference and relevant maturity stage. Do not infer the user’s university from a recommended consortium. Ask a focused clarification if funding readiness or purpose is essential and missing; an early research project is not automatically an investable company.

1. Filter by entity role/purpose and explicit incompatibilities in mandate, stage or geographic remit. Unknown information is marked pending rather than silently treated as compatible or incompatible.
2. Retrieve by application/problem/technology fit using BM25 and frozen provider embeddings over market profiles and evidence. Retain BM25 as a baseline. Academic and market entity retrieval remain separate scopes.
3. Apply small transparent bonuses for documented geographic suitability, relevant stage and university connections. Freeze the initial rule before scoring evaluation cases. A local or affiliated but irrelevant entity must not beat a relevant candidate merely for its connection.
4. Show evidence coverage separately from suitability: missing information reduces confidence and creates a next check, rather than becoming an invented numeric fact.

A university connection can identify a possible introduction route. It never establishes willingness to introduce, current investment interest or project suitability. Old partnerships are not presented as current without supporting dates. Topic embeddings do not establish investor mandates, stage or institutional relationships.

**Gate:** ranking explanations are reproducible from retained fields; no unsupported affiliation/mandate claim; sensible no-match behaviour outside coverage. No universal “best investor” or calibrated probability claim.

## Phase 3 — connect the existing industry agent and outreach

Extend the existing industry investigator to search/read market entities and their evidence, with entity-type and purpose filters. It should choose relevant leads and explain supported fit, missing checks, suggested contact purpose and a source-backed route. Retain the scientific investigator for academic evidence and the selected verifier for recommendation claims; do not add agents merely to increase their count.

Each recommendation includes topic/application fit, geographic remit, stage fit, documented university connection or not-established status, appropriate contact role, sources and remaining checks. The verifier checks factual matching assertions, including affiliations and mandates, rather than certifying future interest.

Connect selected entities to the existing recipient confirmation, editable draft, exact-version approval and mock submission flow. An investor draft requests investment-fit/commercialisation feedback; a company interview asks about problems/workflows/pilots; consultant outreach asks about expertise and engagement scope. An official page/form is an honest fallback when no appropriate email is public; do not invent a recipient to satisfy the email interface.

A minimal later feedback record should identify the entity, date, feedback origin and user-supplied response, linked to the hypothesis discussed. No real response is generated or counted as validation by the model.

**Gate:** first end-to-end market shortlist → source review → appropriate contact route → edited and approved mock message works with existing approval freshness controls intact. No real sending is activated.

## Phase 4 — evaluate before broad expansion

Freeze fresh cases and source snapshots before scoring. Include topic-matched but wrong-stage investors, same-city but wrong-topic companies, documented university links, expired/unknown links, cross-border operating remits, consultant versus buyer purposes, absent contacts and unsupported sectors. Relevant candidates and plausible distractors must exist for each ranking case.

Compare BM25, semantic retrieval and the combined matching rule on the same candidate pool. Measure relevant shortlist recovery/ranking, explicit eligibility violations, factual support, contact-role relevance, honest gaps and source freshness. Report time/API cost and failures separately. Add source-based model grading as supplementary review; it is not independent human truth or proof of market demand.

Keep original V4 and every earlier comparison/adaptation result unchanged. These market cases need their own results; they cannot inherit academic retrieval or whole-agent scores.

## Immediate work order

Collect and review the initial entity profiles and contact sources first; save a coverage/source report. Then implement indexing and matching, connect the agent/outreach workflow, and evaluate. The existing HTML interface is updated last, after backend examples work. No additional academic expansion, model fine-tuning or unrestricted live search is needed for this phase.


### Updated recommendation rule — 21 November 2026

At the user’s request, suggested market profiles must have **both an organisation-level description and a sourced email route**. The eligible pool is **1,366 profiles: 28 reviewed descriptions and 1,338 automatically checked website descriptions**. All 15,056 records remain stored, but project-only leads and profiles without email are excluded before retrieval ranking and again before publication. The pool size is not a relevance score or independent verification of the email recipient; user review remains mandatory.
