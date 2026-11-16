# Finding specific research projects inside European universities

**Coverage update:** The later [bulk European inventory](data-coverage.md) supersedes the initial small-catalogue collection limit. Bulk downloads and curl-based OpenAlex access now work; earlier failed Python probes remain historical observations.
Research date: 16 November 2026. Result: concrete project discovery demonstrated through official pages; automated ingestion and API connectivity remain unverified. This supplements data-sources.md.

## 1. Recommended discovery chain

University identity → official project directory → specific project description → named unit/lead where published → related outputs and project website → retained source passages for RAG.

Use an institution's official domain and known identifiers to restrict discovery. Search results discover URLs; extract and inspect original descriptions before using them as evidence. A paper is not automatically a project, and a project associated with a university is not necessarily coordinated by it.

Three complementary routes cover different parts of the research landscape:

1. Official university project catalogues and unit/project pages, including national and institution-specific research.
2. OpenAIRE organisation-linked projects and CORDIS EU-funded projects.
3. Targeted official-domain search when the directory is missing or incomplete, followed by manual or permitted extraction.

No route establishes complete coverage, especially for unpublished, confidential or unfunded work. Record coverage gaps instead of interpreting missing results as no research activity.

## 2. Direct university catalogues: concrete sources found

| University | Project discovery page | Evidence of usefulness | Access result in this study |
|---|---|---|---|
| Luiss | [Research projects](https://www.luiss.it/en/research/competitive-research/research-projects) | Links to EU, FIS, PRIN, PNRR and other national project descriptions | Directory and linked descriptions readable through web tool |
| Aalto | [Projects](https://research.aalto.fi/en/projects/) | Indexed listings include named investigators, dates and funding/project categories | Indexed official content found; direct open returned 403 |
| TU Delft | [Projects](https://research.tudelft.nl/en/projects/) | Indexed listings show projects, investigators/participants and dates | Indexed official content found; direct open returned 403 |
| Manchester | [Projects](https://research.manchester.ac.uk/en/projects/) | Indexed project records and research roles | Indexed official content found; direct open returned 403 |

For Luiss, the [European catalogue](https://www.luiss.it/en/research/competitive-research/research-projects/european-projects) and [PRIN 2022 catalogue](https://www.luiss.it/en/research/competitive-research/research-projects/prin-2022) were also readable. This matters: national projects need not appear in CORDIS.

The presence of a public research portal does not grant access to its underlying API. Do not rely on a generic public Pure API or bypass access controls. If a portal blocks extraction, retain a discovery link and seek an authorised export, another official page or a documented aggregator record. Indexed status labels can also be stale; compare against explicit dates and retain conflicts.

## 3. Concrete project records verified

### COLLAGE — Luiss

The [official FIS page](https://www.luiss.it/en/research/competitive-research/research-projects/fis) names Vincenzo Lomonaco and describes reusable, adaptive AI research. A [separate official research call](https://www.luiss.it/en/university/bandi/call-applications-award-1-research-grant-entitled-development-continuous-routing-methodologies-automatic-selection-foundational-ai-models-collage-project-fis2023-03382-cup-i53c2500056) connects the project to dynamic model selection and the Department of AI, Data and Decision Science. It lists FIS2023-03382.

This gives institution, project, leader, research focus, a specific work package/task and source links. The call's July–August 2026 dates are recruitment dates, not project start/end dates or a current invitation to collaborate. Project dates remain unknown from these sources.

### AI-Comp — Luiss

The [CORDIS factsheet](https://cordis.europa.eu/project/id/101098332) identifies grant 101098332, Luiss as coordinator/host, a scheduled November 2023–October 2028 period and research on pricing algorithms and recommender systems. An [official university notice](https://www.luiss.it/it/ateneo/news-media/news/progetto-ai-comp-bando-un-contratto-di-collaborazione) independently describes research activity.

This demonstrates a cross-source match using institution, project title and grant identifier. A schedule extending beyond the research date does not independently confirm operational status or partner availability.

### CODYBE — Luiss

The [official FIS page](https://www.luiss.it/en/research/competitive-research/research-projects/fis) identifies Federico Battiston and work on higher-order network interactions. This demonstrates that the same catalogue provides distinct projects with named leads and different methods. Shared hosting on one page must not merge their descriptions.

Small manually derived discovery records are saved in data/examples/university_projects.json. They contain short attributed descriptions and limited supporting excerpts, not complete downloaded source snapshots or verified API responses. They are research seeds; ingestion/reuse checks remain separate.

## 4. OpenAIRE: a documented institution-to-project API route

OpenAIRE's organisation endpoint documents lookup by persistent identifier, including ROR. Resolve the institution to its OpenAIRE organisation ID, then use the projects filter for that organisation. [Organisation lookup](https://graph.openaire.eu/docs/apis/graph-api/organizations/), [project filters](https://graph.openaire.eu/docs/apis/graph-api-v4/projects/filter-syntax/).

Conceptual request sequence, taken from documented capabilities, not executed successfully here:

```text
GET https://api.openaire.eu/graph/v3/organizations?pid=<URL-encoded ROR URL>
  → inspect results and confirm the institution
  → retain its OpenAIRE organisation ID

GET https://api.openaire.eu/graph/v4/projects?filter=organizations.id:<encoded organisation ID>
  → follow documented paging
  → inspect project descriptions and institution relationships
```

Using the documented organisation lookup and project-filter APIs together is a proposed integration. The v3/v4 paths are intentional documented API styles, not interchangeable response contracts. Verify current version, authentication, permitted use and actual fields during the smoke test. First run a broad institution lookup; apply domain/date filters only after checking returned coverage. Do not assume ROR maps to exactly one OpenAIRE record or that every listed grant has all researcher links.

OpenAIRE can also connect projects to research outputs. Inspect the actual relation fields before implementing traversal; do not invent a principal investigator when a record has none. Keep aggregator provenance and inspect original linked sources for key claims.

## 5. CORDIS and national sources

CORDIS supports organisation-oriented project discovery and structured search. Use participant/coordinator identifiers where available, or inspect candidate records from organisation-name search. For bulk data, join projects to organisation-participation records on the programme's project identifier; verify the downloaded schema rather than joining on acronym alone. [Search help](https://cordis.europa.eu/about/search), [organisation/project map](https://cordis.europa.eu/datalab/visualisations/p2co.php?lv=en).

CORDIS is a programme-bounded source. For UK research, UKRI Gateway to Research documents project search and grant-reference retrieval. It also documents endpoint changes, so old examples must not be copied without checking. National connectors are extensions, not prerequisites for the three-day prototype. [Project API](https://gtr.ukri.org/resources/gtrapi-project-api.html), [release history](https://gtr.gtr.ukri.org/resources/releasehistory.html).

## 6. Minimal collection logic for our product

Start with a small university source registry: local ID, official domain, ROR if confirmed, project-directory URLs and allowed source routes. Each source adapter returns the same project record:

```text
local_id, title, acronym, external_ids,
university_links[{university_id, role, evidence_ids}],
unit, scientific_lead, description,
start_date, end_date, reported_status,
source_url, source_version, fetched_at, evidence_ids, unknowns
```

Several universities can participate in a project. Keep coordination, participation, hosting and affiliation as separate sourced relations. A project page can mention companies without proving a formal partner relationship. Cross-source merging prefers exact grant IDs; similar titles/acronyms only propose a manual review. Preserve both names and source variants rather than replacing them silently.

For RAG, index project objectives, methods, resources and partner-role passages with university/project metadata. Exclude menus, unrelated calls and descriptions of adjacent projects on a shared page. A short source section is a useful first chunk; it need not be split further. Structured location/date filters precede relevance scoring.

The scientific specialist searches these project passages and follows the supported university/unit/person links. It can propose complementarity, but resource access and willingness remain questions. The verifier checks that the cited capability belongs to the selected project rather than a neighbouring paragraph.

## 7. Next practical gate

Use the concrete Luiss records to test extraction boundaries and project/lead/university linkage. Then, once the domain is chosen, collect several domain-relevant projects at other European universities and include both relevant and misleading candidates. At least one cross-university complementarity case is needed before judging matching quality.

The discovery route is established. Full European coverage, automated portal extraction and successful OpenAIRE API retrieval are not established. Browser-readable pages and a manually curated snapshot remain a viable first implementation path.
