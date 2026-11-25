# ResearchBridge EU — course submission

Turn a research abstract into evidence-backed academic and market introductions,
then review a tailored outreach draft before opening it in your own email client.

## Start

Requires Python 3.11+ with SQLite FTS5 and a browser. No Python package installation
is required. From this folder:

```sh
python3 scripts/prepare_release.py restore
./run.sh
```

Open http://127.0.0.1:8765. Use `./run.sh --port 8766` if the port is busy.
Local source search and template drafts work without an API key. For AI matching,
copy `.env.example` to `.env`, set your own OpenAI key locally and restart.
Live requests cost money; setup and the verification command below do not.
PDF extraction optionally requires Poppler (`brew install poppler` on macOS,
`sudo apt-get install poppler-utils` on Debian/Ubuntu). TXT, Markdown and DOCX
work without it. A fictional demo PDF is in `output/pdf/`; it is not a real paper.

## Verify saved results without API calls

```sh
python3 scripts/verify_submission.py
```

This verifies shipped file hashes and recomputes the primary benchmark from
archived first outputs, source labels and saved model grades in isolation.
Network connections are blocked during reproduction. It does not acquire new
answers, regrade them or perform another paid evaluation.

## Run the tests

```sh
python3 -m unittest discover -s tests
node tests/frontend_contract.js   # optional, requires Node.js
```

68 offline Python tests cover retrieval, academic and market matching, source and
recipient binding, the HTTP contract and delivery checks; the frontend contract
checks email, image and contact-policy behaviour. No API key or network is needed.

## Contents

- `scripts/`: the web application and the modules it runs (retrieval, academic and
  market matching, verification, drafting), plus `verify_submission.py` and the
  report scripts it uses to recompute the saved benchmarks.
- `tests/`: offline test suite for the delivered code.
- `web/`: hand-written interface, images and display-eligible organisation assets.
- `data/`: required source records, contact provenance, cached document vectors,
  model configuration and compressed evaluation evidence.
- `reports/`: latest workflow benchmark, repeat checks and offline audit.
- `docs/PROJECT.md`: business proposition, architecture and limitations.
- `docs/RESULTS.md`: evaluation design, results against the keyword baseline and limits.
- `submission-manifest.json`: SHA-256 inventory, excluding generated runtime state.

This is a curated, frozen data snapshot, not an always-current web search service.
Setup restores 2,095 academic projects and a 1,351-profile market index without
buying document embeddings again. Email routes are public institutional contacts,
not proof of investigator identity, willingness or deliverability. Sources and
image attribution remain in the retained records and `web/assets/credits.json`.

No keys, personal conversations, user drafts, runtime databases, training weights,
raw catalogue or development report collection are included. The development
repository retains the complete history; this folder is the submission artifact.
Organisation images are bundled into one ZIP to avoid shipping thousands of loose
files. `./run.sh` restores them locally; they remain available for all delivered
academic and market records, not just demo examples.

## Latest extractive revision

This variant includes source-bound research sentence selection and a separately frozen paid four-case development rerun. See `docs/RESULTS.md` (section 2) for before/after RAGAS and branch outcomes. Older result tables describe their original versions. The saved outputs are fresh; retrieval and requests were reused. Current setup/test details: `reports/extractive_revision_setup.json`.

For a stable no-cost presentation use the visibly labelled Recorded walkthroughs (Forest inventory or Thermal measurements), then choose editable template drafting. These replay selected genuine older model results; they are not a new live search or a population accuracy estimate. See `docs/DEMO.md`.
