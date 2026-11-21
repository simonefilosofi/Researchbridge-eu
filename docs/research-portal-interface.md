# Research discovery frontend

Implemented 19 November 2026, without commits. This is a new portal adapter over the retained source corpora; it does not inherit the frozen V4 evaluation scores.

## Business clarity update - 21 November 2026

The landing page now states the service's purpose directly: **find potential partners for your research**. The first screen names the intended users (researchers and university innovation teams), the input (an abstract), and the outputs (a sourced shortlist and tailored email drafts). The three outcome cards explain academic collaboration, industry connections and personalised outreach. Coverage counts remain available in the information dialog, which is also reachable from the mobile footer. No demand, partnership availability, time saving or willingness to pay is claimed as established.

The match cards have explicit Shortlist and Draft email buttons. Draft email adds the chosen match to the shortlist and opens its introduction workspace, preserving any previously edited draft. A visible results-toolbar action also supports preparing multiple selected emails. All draft review and user-controlled sending protections remain intact.

Chrome checks covered the real local source-search example, rendered organisation logos, direct card-to-email navigation, an editable template with a sourced recipient, approval enabling the handoff control and a subject edit disabling it again. The landing page was visually inspected at 1728 x 902 and 390 x 844; the mobile document has no horizontal overflow. These checks used no model calls and sent no messages. Live model matching/drafting and external email-client handoff were not part of this frontend pass.

Checks passed: 25 frontend contract scenarios, JavaScript syntax, two HTTP contract tests and git whitespace checks. Desktop and mobile previews are in `docs/frontend-business-clarity-desktop.jpg` and `docs/frontend-business-clarity-mobile.jpg`. See `reports/frontend_business_clarity.json` for the retained check summary. The retrieval algorithms, source corpora and frozen V4 core were not changed; this interface change does not inherit V4 quality scores.

## Start / reload

The existing Python server must be restarted to load new endpoints and asset handling. In its Terminal, press Ctrl+C, then run:

```sh
cd /Users/simonefilosofi/Desktop/Researchbridge-eu
./run.sh
```

Open `http://127.0.0.1:8765`. The launcher uses the expanded profile. Its default model-cost ceiling remains $0.50; the existing local environment and provider ledger are reused. Optional CLI arguments work through the launcher, for example `./run.sh --port 8766`.

During the initial 19 November implementation, this environment could read the already-running server, but could not bind a new localhost port. The old process was not killed. Browser control timed out; installed Chrome also could not render in the sandbox. A live-model probe could not connect from the execution environment. Consequently, no full browser or successful live-provider end-to-end pass is claimed. In-process workflow tests and DOM/client contract checks passed. A normal user-started server is required for the final visual and live check.

## Experience

The buildless HTML/CSS/JavaScript interface uses architectural and library photography under dark green overlays, warm paper panels, a serif editorial hierarchy, responsive grids, native accessible dialogs, clear focus states and reduced-motion support. Photography is stored locally. All 54 curated organisations and four further universities now have inspected full logos; the wider source catalogue has a separate registry of logo candidates, website icons and unresolved cases. Missing images retain typographic initials. See [organisation-logo-research.md](organisation-logo-research.md) for exact coverage and provenance; photography credits remain in `web/assets/credits.json`.

1. Paste an abstract, or upload PDF, DOCX, UTF-8 TXT or Markdown, up to 2 MB. Extracted text is limited to 24,000 characters and can be reviewed before submission. Files are read locally; binary uploads are not sent to the model or retained as documents. PDF extraction requires the installed `pdftotext` executable. Scanned/image-only or encrypted documents may need pasted text.
2. Choose collaboration, market-feedback or funding intent. Live matching retrieves academic full-abstract vectors from the existing 2,095-project corpus. Market retrieval uses BM25 over the 28 inspected descriptions. A disclosed small lexical expansion aids market recall for energy, forestry and commercialisation. No new dense embeddings are created.
3. Separate scientific and market investigators reason over their respective retrieved evidence. Each chooses only retrieved IDs; unknown IDs, duplicate selections and invalid fit labels are rejected. The market funding filter excludes entities without an explicit investor type. Source facts are supplied to drafting independently of generated matching explanations, preventing those explanations from becoming new factual evidence.
4. Explore match cards, location, source text/dates, academic participants, published email roles and gaps in detail dialogs. Duplicate academic organisations are collapsed; the source project remains visible. Date filtering is scheduled-current, not live confirmation of activity or access. Institutional offices are not labelled as project investigators.
5. Shortlist several matches and prepare one introduction per recipient. Provide your name and optionally institution. AI drafting uses the existing inexpensive configured generation model. An editable template is available without a model call. Missing recipient addresses remain blank with an official-source route; no address is invented.
6. Review/edit recipient, subject and body. Editing any field clears the exact-message review state. Opening an email draft requires the checkbox and an unchanged reviewed snapshot. `mailto:` fills the recipient, subject and plain-text body; the user's configured mail app and browser protocol settings control handoff. The app does not send. Long messages fall back to a downloaded `.eml` with `X-Unsent: 1`; clients may require “Edit as new”. Copy-text export is also available.

The research example performs a real local BM25 search and is labelled **no AI reasoning**. It is not a fabricated model output. Actual match usefulness depends on corpus coverage; no numeric match-confidence percentages are invented. The interface exposes gaps rather than promising current interest, market validation or funding.

## Backend

`discovery_portal.py` is an additive adapter. `web_app.py` adds `/api/discovery`, `/api/connection-draft`, `/api/extract-document`, a portal-ready status flag and confined static asset delivery. Existing investigation, source-review, approval and mock-send endpoints remain intact. New model calls pass through the existing paid transport when jobs run through the web application. No API credential is returned to the browser.

Discovery snapshots are stored locally under the existing web-state directory's `discovery/` subdirectory with opaque IDs. Known project/organisation contacts are read from retained inspected data. Files are validated by extension and bounded content; DOCX XML rejects external entity declarations and oversized entries, and PDF extraction has a timeout. Assets cannot escape `web/assets`, including via traversal. Existing local-host/origin/CSRF protections are preserved.

## Verification

- Python suite: 267 tests, including portal, HTTP-contract and organisation-logo checks.
- JavaScript: 15 DOM/email/image contract checks and syntax check pass without opening an email app.
- Real local retrieval/template smoke: seven academic organisations and seven market organisations for the included heat-pump research example; inspected recipients prefilled when available. This is a functional smoke, not a relevance score.
- Upload fixtures: UTF-8 TXT and DOCX success; unsupported extensions, invalid base64, oversized input and unknown session paths rejected.
- Funding requests do not promote consultants into investors; academic duplicates collapse; missing email does not create a fictional contact; unreturned IDs cannot be published.
- Client checks cover stale approval after edits, recipient/subject injection, Unicode subject encoding, CRLF body preservation, mailto query isolation and RFC822 draft headers.
- All 36 frozen V4 core hashes remain unchanged. No real email, commit or public deployment occurred.

The initial 19 November implementation had no completed browser QA. The 21 November checks above now cover desktop/mobile rendering and the local discovery/template workflow. Successful live model matching/drafting and external email-client handoff remain separate verification tasks.
