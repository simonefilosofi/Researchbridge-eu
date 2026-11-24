# Local HTML application

Run from the repository root:

```bash
python3 scripts/web_app.py
```

Open **http://127.0.0.1:8765**. Stop with Ctrl+C in the terminal that owns the server. Python's standard library serves the HTML/CSS/JavaScript and JSON endpoints; no Streamlit, frontend build or new dependency is required. Credentials stay in the ignored local `.env`; the browser receives only a configured/not-configured flag. Existing public evidence databases and embedding caches must be installed as described in the data setup docs. Recorded examples additionally need `runtime/evaluation_development_v4/`; these ignored artifacts are local, not bundled in Git.

## Workflow

1. Enter a specific research request, including whether academic work, industry investigation or both are wanted. The existing L4 coordinator selects the appropriate role(s).
2. Inspect findings, cited sources, unknowns and proposed next steps. Unsupported topics show a readable explanation; absence of retained evidence is not absence of a real market.
3. Select one proposal for source-bound claim verification. Review is not proof of resource access, market demand or outreach approval.
4. Confirm a relevant contact address and sender name. Where registered public contact evidence matches the entity, inspect its source and freshness. An address entered manually remains unverified. Page/form routes are not converted into fabricated emails.
5. Generate an editable model draft, or explicitly choose the non-model template. Templates are labelled and free of model calls. An existing draft for the same selection/recipient is returned without another generation request.
6. Save edits as a new message version. Review the exact recipient/subject/body and approve that version. Unsaved edits disable submission; a new version clears approval, and changing the recipient clears its confirmation.
7. Record a mock send. No real email is delivered. The backend enforces version/hash approval, source context, duplicate protection and truthful simulation states.

Recorded-example buttons load saved real development outputs and, when available for the selected proposal, the matching saved review. They do not pretend the user's newly entered request has been researched. A recorded review must match its original parent and current source hashes; storage key ordering is handled by reconstructing the original packet, not weakening freshness validation. A saved example without the selected review directs the user to live review.

## State and spending

Application history is separate from earlier CLI work, in ignored `runtime/web_application.db`. Provider usage and reservations are under ignored `runtime/web_state/`. A persistent $0.50 estimated-cost ceiling applies by default, including investigation, verification, query embedding and model drafting. The page updates spend after jobs. Requests are serialised and duplicate request IDs return the existing job. Unknown provider usage blocks further paid work until reconciled; no automatic retry is introduced.

Optional arguments:

```bash
python3 scripts/web_app.py --port 8766 --db /path/to/application.db \
  --state /path/to/web-state --max-cost-usd 0.50
```

The server binds loopback only. It checks Host/Origin, requires same-origin JSON POSTs with an application header, limits payload size, exposes only three fixed static assets, keeps secrets out of responses, and renders source/model text through DOM text nodes. No real transport or external publishing endpoint exists.

## Verification performed

Seven integration tests cover the recorded-review-to-template-to-mock path, changed parent rejection, edit/approval version safety, idempotency, local-origin policy, recipient confirmation and avoiding duplicate model generation. The full backend suite totals 182 tests. JavaScript syntax checks pass.

Browser QA exercised recorded forest research, source review, template editing, approval, editing an approved version (submission disabled), saving/reapproving and a simulated receipt. A separate live forest request, live selected verification and actual model drafting also completed through the browser. The generated model draft remained editable and unapproved. Desktop rendering was inspected; a phone-sized viewport had no horizontal overflow and was reset afterward. Screenshots are saved separately for documentation. Browser testing used a user-started server because the tool sandbox cannot bind a local socket; it was not stopped by the agent because it belongs to the user.

The serving Python process does not hot-reload backend code. Restart it after Python changes; reload the page after static changes. The recorded/mock browser check used dummy addresses and sender names. No real email or publication occurred. This is a local course prototype, not a deployed multi-user service; broad contact discovery, authentication, scheduling activation and production email delivery remain outside this interface.

## Academic contact enrichment

The interface now loads a merged registry and imports the separately researched academic contact database at startup. Exact university name/country matches replace the two hard-coded academic-name heuristics. Specialist units require a disclosed lexical topic match, and contact cards show the person/team, role, scope note and source retrieval date. Institutional contacts are not presented as project investigators. A backend restart is required to activate these additions. See [contact counts, provenance and limitations](academic-contact-research.md). Integration tests cover matching and safe merging. A live expanded academic investigation, selected review, Mannheim contact cards and an editable unapproved template were verified in the browser.

## Expanded profile

Run `python3 scripts/web_app.py --profile expanded` after preparing the local expanded databases and embedding cache. The startup check refuses incomplete assets. The page discloses 2,095 projects, full-abstract retrieval, five bounded industry themes and the disabled adapter. Profile-specific factories, prompts and bounded output schemas are scoped under a lock; baseline V4 remains available with the default command. Restart Python after backend changes.

The final restarted browser check and any content limitations are recorded in [expanded results](embedding-strategy-results.md). The expansion does not activate real email delivery, scheduled refresh or automatic outreach approval.

The final expanded browser policy check exposed a remaining planner error: an unreturned industry source ID was blocked, leaving the run incomplete. Academic discovery, contact suggestions and an editable unapproved template worked. See [retained browser evidence](embedding-strategy-results.md). Expanded reliability and independent content grading remain open.
