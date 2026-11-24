# ResearchBridge EU — European data feasibility research

**Coverage update:** The later [bulk European inventory](data-coverage.md) supersedes the initial small-catalogue collection limit. Bulk downloads and curl-based OpenAlex access now work; earlier failed Python probes remain historical observations.
Research date: 16 November 2026. Scope: university-centred academic collaboration and research-to-industry investigation in Europe. Status: first source-feasibility study, not a completed domain corpus or working integration. No scientific domain has been selected. The HTML interface remains the last implementation task.

## 1. Decision supported by this research

A bounded prototype appears feasible using an institution identity layer, research evidence linked to those institutions, and a smaller set of documented industry problems and collaboration routes. No single reviewed source supplies all of this. We should assemble a curated corpus rather than attempt an exhaustive European university crawler.

Recommended starting combination: ROR for university identity; OpenAlex for scholarly discovery; selected CORDIS project records; official university/laboratory pages for capabilities and contact routes. Add selected Enterprise Europe Network (EEN) requests for explicit partnership needs, preserving intermediary contact routes. These are recommended roles, not tested integrations.

The key product output is a specific, evidenced connection to a university and its research activity. A university homepage, publication count or broad topic label is insufficient evidence for complementary fit.

The hard data gap is a researcher's current unmet needs, availability and willingness to collaborate. Ask the user about their own needs, and label the candidate's interest unknown until supported by a current explicit request or attributable stakeholder feedback. Even an explicit partnership request does not establish interest in our particular proposal.

## 2. Research method and limits

This study reviewed official documentation, indexed official university content and European institutional sources. It distinguishes documented access from tested access. It did not bulk-download data, inspect every university, verify individual researchers, run retrieval benchmarks or establish reuse permission for every potential page.

Two read-only API probes were attempted from the local Python environment: ROR organisation search for Luiss and OpenAlex institution search for Luiss. Both failed at hostname resolution before receiving an HTTP response. This establishes a workspace connectivity limitation, not an API outage or an authentication failure. Provider/API feasibility still needs a successful response and a saved sample record in Phase 1. The EHESO API documentation also returned HTTP 403 through the web research tool, although indexed documentation was available.

Access rules change. Record the actual status and response when implementing each connector. Do not request accounts, send activation emails, or incur paid usage automatically as part of ingestion.

## 3. Data requirements and evidence standard

| Entity or claim | Minimum useful information | Preferred evidence | What remains unknown |
|---|---|---|---|
| University | Canonical name, country, official website, identifier | ROR plus official institution page | Completeness of subdivisions |
| Research unit | Name, parent university, research focus, methods/resources | Official lab/centre page | Availability for a new project |
| Researcher | Name, institutional association, relevant work, official profile | Current university profile plus identified publication/project | Willingness, workload; PhD status unless explicit |
| Research contribution | Question, method, result and limitations | Abstract, project description or accessible paper | Capabilities not actually evidenced by the work |
| Complementary capability | Specific missing resource matched to documented capability | Facility, dataset or group page | Access permission, cost, suitability for the user's exact experiment |
| Industry opportunity | Attributable problem/request, organisation or intermediary, constraints | Explicit technology/R&D request or official challenge | Budget, purchasing intent and product-market fit |
| Funding | Instrument, applicant type, geography, stage, dates, route | Specific official programme/call | Eligibility where required facts are missing |
| Conference | Exact edition, topic, organiser, location, deadline | Official edition/submission page | Acceptance or participation availability |
| Contact route | Email, web form, office or intermediary; source URL | Official contact publication | That a route is direct or that the recipient will respond |

Every factual field should retain its supporting source version and passage. Derived suggestions must be labelled inferred. A named university is mandatory in academic recommendations; a named person is optional when only a lab or institutional route is supported.

## 4. Source assessment

### 4.1 ROR — university identity backbone

ROR provides organisation identifiers, alternative names, locations, websites, types and organisation relationships. Its registry is available through an API and data dumps under CC0. It is global: our application must apply the configured European country scope. [Registry](https://ror.org/registry), [schema](https://ror.readme.io/docs/ror-data-structure).

ROR explicitly does not aim to capture every school or department. Therefore it can identify the parent institution, but cannot substitute for laboratory and department evidence. Retain organisation type; a research organisation is not automatically a university. [FAQ](https://ror.org/about/faqs/).

**Use first:** resolve selected institutions and their aliases, then maintain local IDs and source links. **Do not:** infer expertise from registry membership or automatically accept a fuzzy name match. Access is documented, not locally verified.

### 4.2 OpenAlex — scholarly discovery and institutional links

OpenAlex exposes works, authors and institutions through its API, supports identifier-based queries, and describes its data as CC0. Basic access and higher-budget keyed access are documented; exact budgets should be read at setup rather than hard-coded into our design. [API](https://help.openalex.org/api/), [authentication](https://help.openalex.org/api/authentication/).

Work records can include an abstract inverted index. It may be absent, and reconstructed text can need cleaning. Use it for retrieval where available; record missingness rather than generate a replacement abstract. Verify relevant original/repository content and its terms before retaining full text. [Work attributes](https://help.openalex.org/data/works/attributes/), [missing abstracts](https://help.openalex.org/access/snapshot/).

Authorship records link a person to affiliations on a particular work. They do not establish current employment. Match people using identifiers and verify current profiles before outreach; never merge solely by name. [Authorships](https://help.openalex.org/data/authorships/).

**Use first:** discover a small number of relevant works within selected institutions. **Do not:** rank collaborators by citations as a proxy for fit, assume every work has an abstract, or infer current PhD status from authorship.

### 4.3 CORDIS — European funded projects and partnerships

CORDIS offers project/results information and downloadable programme datasets containing projects and participating organisations. This provides useful project descriptions and historical collaboration evidence, but covers EU-funded activity rather than all European research. [Projects](https://cordis.europa.eu/projects).

Machine-readable downloads are available, subject to stated copyright conditions. Its Data Extraction API requires a registered user's key; CORDIS recommends its regular interface for low-volume exports. For this prototype, a few selected records or an appropriate existing export are simpler than implementing the DET workflow. [Reuse/services](https://cordis.europa.eu/about/services), [DET access](https://cordis.europa.eu/about/dataextractions-api).

**Use first:** source passages describing objectives, partner roles and results. **Do not:** equate awarded funding with investment availability, technical capability with accessible facilities, or a prior partnership with willingness to start another.

### 4.4 Official university research and collaboration pages — essential grounding

These pages are necessary to understand specific units and appropriate organisational routes. They may require manual curation because structure, language and extraction quality vary. A publicly readable page does not establish unrestricted copying or an open API. Check terms, extraction behaviour and content licence before automated ingestion or redistribution.

The spot-check below finds useful source types across six European countries. It is not a domain shortlist and does not mean all six belong in the first corpus.

| Institution | Country | Official material found | Product implication |
|---|---|---|---|
| Luiss | Italy | Research enhancement and research-centre/business links | Support social-science impact and commissioned research without requiring a patent-transfer model |
| UNWE | Bulgaria | Research-centre directory, including energy, sustainability and market-related centres | Centre names help discovery, but require deeper pages before capability matching |
| TU Delft | Netherlands | Portal for researchers/units/output; tech-transfer and market-exploration routes | Connect research evidence with the appropriate collaboration pathway |
| Aalto University | Finland | Corporate research collaboration, doctoral collaboration and innovation services | Preserve collaboration type; an industry-funded doctoral route differs from a ready-made partnership |
| ETH Zurich | Switzerland | Industry Relations and collaboration support | Include non-EU European institutions and office-level contact routes |
| University of Manchester | United Kingdom | Research Explorer and project records | Include non-EU Europe and distinguish dated projects from current available resources |

Supporting official pages:

- [Luiss research enhancement](https://www.luiss.it/en/university/third-mission/enhancing-research).
- [UNWE research centres](https://faculties.unwe.bg/infrastructure/en/structure/render/478). Another nominally English directory returned Bulgarian text: language labels cannot be trusted as content-language guarantees. [Directory](https://www.unwe.bg/en/structure/render/472).
- [TU Delft portal](https://research.tudelft.nl/) and [tech-transfer routes](https://www.tudelft.nl/en/research-support/dissemination/tech-transfer).
- [Aalto collaboration](https://www.aalto.fi/en/corporate-collaboration/research-collaboration-and-innovations) and [innovation services](https://www.aalto.fi/en/services/innovation-services-unit).
- [ETH collaboration options](https://partnerships.ethz.ch/collaborate-with-eth/collaboration-options.html).
- [Manchester project records](https://research.manchester.ac.uk/en/projects/).

Important distinction from the Luiss source: do not require every university to have a conventional Technology Transfer Office. Store office type and function as evidenced: research centre, corporate relations, knowledge transfer, innovation services or TTO.

### 4.5 EEN — explicit technology and partnership requests

The EEN directory offers filters for profile/partner/partnership type, development stage, technology/market keywords and target countries. These are promising industry-investigation inputs. Its coverage is international, so European product filters still apply. [Directory](https://een.ec.europa.eu/partnering-opportunities).

The Commission's portal manual explains that profiles are anonymous and expressions of interest go through local EEN offices. A reviewed enquiry page explicitly says requests are handled by EEN partners rather than sent directly to the creator. Therefore retain profile reference, contact method and intermediary; do not fabricate the anonymous company identity or email. [Manual](https://ec.europa.eu/info/funding-tenders/opportunities/docs/2021-2027/common/guidance/om_en.pdf), [enquiry example](https://een.ec.europa.eu/partnering-opportunities/partnership-contact?channel=303D3CC1-6B8C-4A3A-9A5A-FC0BD72AD13A&destination=%2Fpartnering-opportunities%2Frd-consortium-partners-sought-ai-assisted-game-prototyping-educational&guid=8B110A32-E2EB-4228-9129-019FFB46B685).

**Use first:** manually inspect a few domain-relevant requests and record permitted attributed passages or links. A public ingestion API and bulk-reuse permission have not been established. Outreach may need a prepared form response instead of email. Do not submit forms during research.

### 4.6 Secondary sources: useful, but outside the first integration set

| Source | Potential use | Decision/limitation |
|---|---|---|
| OpenAIRE Graph | Publications, datasets, software, projects, institutions and their connections | Alternative/enrichment after core sources; avoid duplicating OpenAlex ingestion initially |
| EHESO/ETER | Higher-education institution data and institutional context | Optional cross-check; not a research-capability database; some data are restricted |
| ORCID | Identity and researcher-controlled public profile enrichment | Store known IDs first; defer connector until access terms/use case are reviewed |
| European university alliances / ENGAGE.EU | Curated network membership and candidate institutions | Useful seeds and network context; membership does not evidence a scientific fit |
| Funding & Tenders Portal | Calls, organisation partner search and programme documents | Curate a few exact opportunities later; no automated connector assumed |
| EIC Fund | Example of a specific investment pathway | Later-stage eligibility-aware extension; not a universal investor match for an abstract |

OpenAIRE documents connected entities and current API styles. Its API metadata is described as CC-BY, while PDF access has separate restrictions. Check the current API/authentication contract before integration. [Graph API](https://graph.openaire.eu/docs/apis/graph-api-v4/), [acceptable use](https://www.openaire.eu/terms).

EHESO documentation describes an API-key-protected HEI layer. ETER also states that some confidential information has research-only/non-disclosure conditions. Exclude restricted data from the demo corpus. [API documentation](https://observatory.eter-project.com/api-doc/), [restrictions](https://eter-project.com/data/overview-data/privacy-and-data-protection/).

ORCID's Public API terms restrict use in revenue-generating services. A course prototype and a future business cannot assume the same integration rights; the Member API documentation describes another access route. This connector is unnecessary for the first build. [Public terms](https://info.orcid.org/public-client-terms-of-service/), [read-data tutorial](https://info.orcid.org/documentation/api-tutorials/api-tutorial-read-data-on-a-record/).

The alliance map and ENGAGE.EU membership page can seed university records, but relationships require their own source dates. [European alliances](https://education.ec.europa.eu/education-levels/higher-education/european-universities-initiative/map), [ENGAGE.EU](https://www.engageuniversity.eu/about-us/).

The Funding & Tenders Portal supports opportunity and partner discovery. An individual call's rules determine eligibility. EIC investment is linked to specific selection routes and company requirements, not merely an interesting research topic. [Portal](https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/about), [EIC approach](https://eic.ec.europa.eu/eic-fund/eic-fund-investment-guidelines-approach_en).

Conferences require a domain before useful editions can be selected. Use official edition pages; this study has not verified a conference inventory, investor shortlist or future deadlines.

## 5. Minimal data design resulting from the study

Keep the university layer explicit, without adding a graph database. Store entities and relationships in small versioned JSON records initially; retain evidence documents/chunks in SQLite. ROR IDs identify institutions when available, DOI identifies works, ORCID can identify people when known, and CORDIS IDs identify funded projects. A missing external ID is allowed with a local ID and evidence.

Required relationships: research unit belongs to university; researcher associated with unit/institution during an evidenced period; work authored by researcher with publication-time affiliations; project has participating organisation; source passage supports claim; contact route belongs to an entity or intermediary.

Do not force one university per paper, person or project. Research units without ROR records inherit a sourced parent link, not an invented registry ID. Keep historical and current affiliations distinct. Dates, country and explicit conditions are structured filters; capabilities and needs are grounded text retrieved through RAG.

Additional provenance fields: content language, access method, evidence date, fetched date, reuse/terms URL and review status. Inferred English query terms may help retrieval, but preserve original passages and label translations. For the first domain, prefer sufficient English-source coverage and document that language limitation.

An output should answer: which university, which unit/person/project, what documented capability, how it complements this user, what contribution each side could make, what remains unknown, and what verified contact route is available.

## 6. Initial corpus and evaluation design

Select one domain, then choose roughly 5–8 universities across at least three European countries. These are proposed prototype targets, not coverage claims. Include non-EU Europe where relevant. Start with 20–30 documents; increase only if development cases expose missing evidence. Institutions are not documents: one institution may need multiple unit, project, paper and contact sources.

Before collection, write T01 (similarity), T02 (cross-vocabulary complementarity) and T06 (clarification) expectations. For each positive case include at least one genuinely supported candidate and plausible distractors. Include negative cases where a university has a similar topic but lacks the required resource, a historical project is mistaken for current access, or a published industry request has an intermediary contact route.

Evaluate entity-level retrieval separately from passage-level evidence. Test country filters, absent abstracts, ambiguous names, stale affiliations and unsupported assertions of availability. Do not curate held-out final cases into guaranteed success after freezing the corpus.

## 7. Agent responsibilities grounded in actual data

- Scientific collaboration: academic entities, user-confirmed needs and source-backed capabilities; query complementary methods/resources, not just topics.
- Industry investigation: explicit requests, documented problems and constraints; return a hypothesis and validation questions, preserving contact restrictions.
- Critical verification: read original supporting/contrary passages; challenge capability overclaims, publication-time affiliations, stale opportunities and inferred demand.
- Coordinator: choose the relevant investigation; clarification before retrieval when the essential objective is missing. The small corpus does not justify calling every agent for every task.

All roles use the same retained evidence base. Restrict discovery by role, but give the single-agent baseline the union of equivalent information and comparable budgets. Offline local RAG comes first; freeze captured discovery responses for replay. Interface work comes last.

## 8. Next research gate before application code

1. Choose the scientific/application domain; do not silently treat the previously suggested energy/buildings domain as agreed.
2. Resolve the initial university list and inspect specific units rather than only institution homepages.
3. Collect permitted source snapshots and at least one concrete complementary collaboration case, with provenance and distractors.
4. Obtain successful ROR/OpenAlex sample responses in a network-enabled environment, or document a deliberate manual snapshot fallback.
5. Find a relevant explicit industry request or documented problem, retaining its actual contact mechanism.
6. Confirm T01/T02/T06 expected evidence, unknowns and routing; only then finalise ingestion and retrieval implementation.

**Assessment:** proceed with the university-centred, curated local RAG approach. The shared source foundation is identified. Domain-specific corpus adequacy, actual API connectivity, researcher/current-contact checks and any live extraction remain open. This study is not evidence of validated market demand, comprehensive European coverage or a completed data pipeline.


## 9. Follow-up: specific university projects

[Project discovery study](university-project-discovery.md) demonstrates official university project catalogues, OpenAIRE organisation-to-project filtering and cross-source grant matching. Three manually derived Luiss examples are saved in data/examples/university_projects.json. COLLAGE supplies a concrete nationally funded case; AI-Comp supplies a university–CORDIS cross-check. Some research portals were indexed but returned 403 on direct opening; automated ingestion is not established.
