# Academic contact research and database

Research completed on 18 November 2026. The new contact database contains **36 selected published email routes and 27 official page routes for 24 universities**, including all ten ENGAGE.EU institutions. Twenty-two of these universities have at least one established public email; Oxford and KU Leuven have page-only routes in this pass. Existing ETH Zurich and University of Helsinki contact evidence is retained separately in the original registry and remains available through the merged web registry.

This is a bounded first enrichment pass, **not contact coverage for all 984 institution-name/country pairs** in the expanded corpus. It prioritises the ten alliance institutions and fourteen other universities represented in the active pilot. Contacts are selected for purpose, not gathered indiscriminately from page footers. Admissions, press, privacy, recruitment, IT and unrelated service addresses are excluded. A research office or technology-transfer route is not an identified project-team email.

## Coverage

| University | Selected emails | Official page routes |
|---|---:|---:|
| University of Mannheim | 3 | 1 |
| Luiss University | 3 | 1 |
| NHH Norwegian School of Economics | 1 | 1 |
| Tilburg University | 1 | 1 |
| University of National and World Economy | 1 | 1 |
| University of Toulouse Capitole | 1 | 1 |
| WU Vienna University of Economics and Business | 1 | 1 |
| Hanken School of Economics | 2 | 2 |
| Ramon Llull University | 2 | 1 |
| University of St.Gallen | 2 | 1 |
| TU Delft | 1 | 1 |
| KTH Royal Institute of Technology | 1 | 1 |
| University of Oxford | 0 | 1 |
| Politecnico di Torino | 5 | 2 |
| KU Leuven | 0 | 1 |
| University of Cambridge | 1 | 1 |
| University of Manchester | 2 | 1 |
| EPFL | 2 | 1 |
| Politecnico di Milano | 2 | 1 |
| Lund University | 1 | 1 |
| Chalmers University of Technology | 1 | 1 |
| University of Groningen | 1 | 1 |
| Technical University of Denmark | 1 | 2 |
| Ghent University | 1 | 1 |

Exact CORDIS-ID/name/country links connect these universities to retained project participation records. In the expanded 2,095-project corpus, **633 projects** have at least one participating institution with a registered route; in the active 250-project pilot the number is **77**. These counts are before topic guards and include page fallbacks. They do not mean those projects have suitable email addresses or direct investigator contacts. Historical links in the full catalogue remain historical.

## Contact levels and examples

- Research and innovation offices: Luiss research funding/centres/third mission; NHH Research Administration; WU Research Service Center; Ramon Llull Research and Innovation; St.Gallen Grants Office.
- Alliance routing: Tilburg's published ENGAGE.EU coordinator, UNWE's alliance mailbox and Toulouse Capitole's ENGAGE research office. These are explicitly fallback/intermediary routes.
- Technology-transfer offices: KTH, EPFL, Politecnico di Milano, Lund and Chalmers. Cambridge's email is specifically international outreach; its general enquiry route is the official form.
- Specialist units: Hanken's joint Centre for Corporate Responsibility, DTU HybridWork-Lab, Politecnico di Torino's DET research/transfer offices, TU Delft's Digital Competence Centre, Manchester SEED/Humanities and a Groningen life-science transfer officer. Scope restrictions are shown and topic guards prevent automatic display for unrelated requests.

Every email is supported by an inspected public source. Some websites encode publicly displayed addresses in mail links, Cloudflare email spans, TYPO3 tokens or Groningen base64 spans. The importer decodes only those recognised markup formats without executing scripts. It also handles trailing Unicode whitespace in a published Lund mail link. It never constructs an address from a naming convention.

Oxford illustrates why search results alone are insufficient: its old research-support content redirected to a replacement site. The old mailbox was not imported. Its current official [research collaboration page](https://www.ox.ac.uk/research/collaborate-with-us/working-in-partnership/collaborate) is a page-only fallback, reviewed through the web reader after direct HTTP requests returned 403. The local evidence for that one route is explicitly marked as a manually paraphrased excerpt, rather than an archived full page. Tilburg's KTO page also returned 403; the official alliance's coordinator page provides the alternative route.

## Files and database

- `data/academic_contact_sources.json`: 27 reviewed source entries, approved addresses, office/person labels, role evidence, topic restrictions, provenance and source retrieval dates.
- `data/academic_contact_entities.json`: exact retained institution names, countries and CORDIS IDs; includes the two previously registered universities for matching.
- `data/web_contact_sources.json`: merged web registry. The original frozen `data/contact_sources.json` is unchanged.
- `runtime/academic_contacts.db`: separate local SQLite database containing contacts, check history, raw/normalised hashes, institution identities and project-to-institutional-route links. It contains no message approvals or submission history.
- `runtime/contact_research/raw/`: retained source pages and the explicitly marked Oxford excerpt; ignored by Git. `manifest.json` records hashes.
- `reports/academic_contact_research.json`: tracked counts, selected routes, sources, gaps and limitations.
- `scripts/academic_contacts.py`: reviewed-source import, public email decoding, exact entity matching, topic guard and non-destructive application DB merge.

The archived pages were fetched during this research. Import into the contact tool is deliberately marked **replay**: loading a retained file does not represent a new live page check. The database retains the actual source retrieval date separately. Suggested routes therefore request an official-page recheck. Publication is not verified deliverability, stakeholder interest or permission to send. No emails, SMTP probes or test messages were sent.

The app loads the merged registry and copies contact rows/checks from this separate database at startup. Importing does not replace user runs, selections, drafts, approvals or mock receipts, and repeated startup merges do not duplicate checks. Published contact suggestions must still be explicitly confirmed before drafting. The selected message still requires exact-version approval before mock submission.

**Restart the existing Python server to activate the new backend code:** stop it with Ctrl+C in its owning terminal, then run `python3 scripts/web_app.py` again. Static page reload alone does not reload Python. The agent did not stop or replace the user-owned running process.

## Reproduction and next enrichment

With the retained archive provisioned locally:

```sh
python3 scripts/academic_contacts.py
python3 scripts/contacts.py --db runtime/academic_contacts.db \
  --sources data/academic_contact_sources.json suggest --entity university:luiss --purpose academic
```

The importer makes no network or model calls. Another machine needs the retained archive or a new reviewed fetch; the Git registry alone is not a downloaded evidence database. Bounded refresh for these sources should preserve the decoding, purpose review and source dates. Existing monthly refresh defaults still cover the original small registry; the new academic archive is **not automatically kept current** by that job.

The remaining work is breadth across other institutions and project-specific enrichment. For a shortlisted project, check its official website/team page and use a published investigator or lab contact when clearly linked. Otherwise retain an explicitly labelled institutional fallback. Do not infer the lab or investigator from the university's participation alone.
