# Reproducible setup for the current course application

## Requirements

- Python 3.11 or newer with SQLite FTS5 support. The application uses the standard library; no PyTorch, Transformers, Streamlit, npm installation or training environment is required.
- A browser. Node.js is needed only to run the frontend contract checks.
- Poppler's `pdftotext` for PDF uploads: `brew install poppler` on macOS, or `sudo apt-get install poppler-utils` on Debian/Ubuntu. TXT, Markdown and DOCX input use the standard library. Missing Poppler is reported explicitly; paste the abstract or use another supported file type.
- OpenAI API credentials only for live planning, query embeddings, reasoning and model drafts. Local search and editable templates work without credentials.

## Start from a checkout

Run in the repository root:

```sh
python3 scripts/prepare_release.py restore
python3 scripts/prepare_release.py check
./run.sh
```

Open `http://127.0.0.1:8765`. To choose another port, use `./run.sh --port 8766`. Starting `python3 scripts/web_app.py --profile expanded` also provisions missing current-release assets automatically.

The default launcher selects the current expanded application. The historical baseline and old investigation/replay experiments require their original optional runtime archives; they are not the current portal setup path.

For live mode, copy `.env.example` to the ignored `.env`, configure `OPENAI_API_KEY` locally and restart. Never put the key in Git or send it in chat. The shipped document cache uses `text-embedding-3-small` (1,536 dimensions); selecting another encoder requires a separate index and evaluation. Keep the evaluated model configuration when reproducing results.

## What is restored

`data/release/academic_assets.zip` contains only:

- 2,095 selected project objectives, metadata, source links and academic participations in the full-abstract database.
- Exactly the 2,095 required existing document vectors, retaining their original JSON values.
- Existing vectors for 25 bounded industry evidence notes used by the historical expanded backend.

`data/market/guided_market_index.sqlite.gz` restores the market description index for 1,351 usable profiles with public email routes. Both packages have checksum manifests. Restore refuses invalid packages and never overwrites existing runtime files. To investigate an inconsistent existing cache, move it aside deliberately and rerun setup; existing user state is not silently deleted.

No raw 413-MiB catalogue, API credentials, user query vectors, conversations, email drafts, application database, paid-request ledger or model training weights are exported. Setup performs zero provider requests and does not buy document embeddings again. Live query embeddings still cost money.

These assets are dated snapshots, not a promise of current project activity or interested partners. Monthly refresh remains an explicit operation with its own checks; setup does not silently update a frozen evidence set or regenerate embeddings.

## Verify without credentials

```sh
python3 scripts/check_release_setup.py
python3 -m unittest discover -s tests
node tests/frontend_contract.js
```

The setup checker copies tracked and intended untracked working-tree files to an isolated directory, excludes credentials/runtime state, restores caches and exercises the actual HTTP service, TXT extraction, local discovery and sourced template drafting. It records `reports/release_setup_verification.json`. `--keep` retains that temporary checkout for inspection.

In a clean checkout, 11 historical integration checks are explicitly skipped when their optional original frozen catalogue, pilot, contact archive or exact transport recordings are absent. Current portal tests and the new complete-workflow benchmark do not depend on those historical archives. On the original development machine, those historical checks still run. Skips must be reported separately from passed tests.

The clean-checkout verification is performed on the development machine. It demonstrates removal of hidden runtime/credential dependencies for the current app, not independent reproduction on another operating system or a teammate usability study.

## Final workflow evaluation

The selected current application is evaluated separately under `data/workflow_evaluation/` and `runtime/workflow_evaluation/`. It covers both research and market branches, contact gaps, academic/market drafting, constraints and attacks. The earlier market V3 10/10 retains its narrower scope. Do not rerun consumed final requests for prompt tuning or combine scores from different revisions into one claimed accuracy.


## Current repaired workflow

The default portal now uses `RevisedDiscoveryPortal` with the frozen development-selected configuration in `data/workflow_repair/selected_configuration.json`: semantic academic retrieval and Mini scientific selection/verification, plus existing market controls. Both email types use a project-only Mini writer and code-inserted source facts. Live output is one best academic and one best market introduction. Local preview is explicitly unassessed source search. Original public document vectors remain unchanged.

The repaired workflow passed 8/10 strict fresh final cases, with two academic relevance errors retained. See [current results and limitations](workflow-repair-results.md); earlier benchmark protocols are historical snapshots. Reproducing a historical freeze requires its archived code in an isolated checkout.
