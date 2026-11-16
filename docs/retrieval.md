# Local project retrieval

Status: persistent SQLite catalogue and lexical BM25 retrieval implemented. No model calls, internet search, embeddings or recommendation agents are needed for this step.

## Commands

Run from the repository root with Python 3 and SQLite FTS5 support:

```sh
python3 scripts/build_database.py
python3 scripts/search_projects.py "algorithmic collusion recommender systems"
python3 scripts/search_projects.py "clinical validation patient datasets" --limit 5
python3 scripts/search_projects.py "renewable energy" --country IT
python3 scripts/search_projects.py "solar carbon capture" --status all
python3 -m unittest discover -s tests -v
```

Use `--as-of 2026-11-16` to reproduce the initial smoke-check date. `--db PATH` selects another database; the builder also accepts `--data-dir PATH` for prepared inventories. Missing data/database and unsupported FTS5 produce explicit errors.

## Stored data

The builder imports the education-institution inventory, three project inventories and their European participation records into `runtime/researchbridge.db`. Tables contain institutions (ROR identity and original record), projects (objectives, source URLs, dates and metadata), participations (CORDIS institution roles and candidate ROR links), and build metadata. An external-content FTS5 index searches project titles, acronyms, objectives and keywords.

The initial build contains 5,887 institution identities, 82,813 projects and 441,336 participation rows. Some source participation rows repeat or lack an organisation ID; they are retained. Displayed academic participant records use DISTINCT. Name-matched ROR links remain explicitly unverified and are not merged into asserted institution identities.

A complete database is built in a temporary sibling file, checked for foreign-key and SQLite integrity errors, closed and atomically substituted for the target file. A failed build leaves the prior database in place. This is a full local index rebuild from prepared files, not a source downloader, incremental synchroniser or historical evidence-version store.

## Search behaviour

Queries become quoted literal tokens joined with OR after basic stopword removal. This permits partial lexical matches without interpreting user text as SQL or FTS operators. BM25 weights title, acronym, objective and keyword matches; lower scores rank first. Scores are retrieval rankings, not probabilities of fit or confidence. The baseline does not understand semantic complementarity.

Every result must have a European HES participation from the prepared inventory. HES includes higher/secondary education bodies, not only standalone universities. The optional country filter applies to those academic participants, not merely any company in the consortium. Default ongoing filtering requires start date <= as-of date <= end date, SIGNED project status and at least one academic participation not reported ended. It does not certify operational activity, current staffing, resource access or willingness. Historical search is explicit through `--status all`.

Results contain project IDs, metadata, the source update date, a bounded objective excerpt, CORDIS URL and academic participant details. Brackets highlight matched words; an excerpt is not a generated research interpretation. All academic participants are shown with their ended flags, including historical participants, while the default eligibility check requires at least one non-ended academic participant. Unknown geography or dates cannot silently qualify a record for current filtered discovery.

## Verification and remaining work

Six synthetic-fixture tests cover full objective/source retrieval, unknown/injected ID rejection, current/academic filters and source links, historical/country/no-result behaviour, literal read-only query handling, and failed rebuild preservation. Five real-catalogue smoke cases are recorded in [retrieval_smoke.json](../reports/retrieval_smoke.json): known-project retrieval, complementary-resource wording, an Italian-participant filter, historical search and no evidence. AI-Comp ranks first in the known-project case. On the initial machine, database construction took about 7.1 seconds and the four nonempty smoke queries about 18–25 ms each; the database occupies about 434 MB. These are local measurements, not deployment guarantees.

Scientific relevance and cross-vocabulary complementarity still require prewritten expected outcomes and human evaluation. Next, inspect source passages and candidate quality, then add one model-grounded answer over retrieved evidence. The full specialist system and HTML interface remain later work.


The full-objective reader and three labelled development cases are now available. See [retrieval development evaluation](retrieval-evaluation.md) for the known freight/clinical false positive and currently unimplemented clarification behaviour. Run `python3 scripts/read_project.py PROJECT_ID` and `python3 scripts/evaluate_retrieval.py`.
