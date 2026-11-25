# ResearchBridge EU

Turn a research abstract into evidence-backed academic and market introductions across Europe, then review a sourced outreach draft before it leaves your hands.

AI Frontiers: Large Language Models (EM84), Luiss, 2026.

## Start here: `submission/`

[`submission/`](submission/) is the course deliverable: a self-contained, runnable package with pinned data snapshots and the saved benchmark evidence.

```sh
cd submission
python3 scripts/prepare_release.py restore
./run.sh
```

Open http://127.0.0.1:8765. Requires Python 3.11+ and no package installation. Local search and template drafts work without an API key; for AI matching, copy `.env.example` to `.env` and add your own OpenAI key.

Verify the saved results offline, with no API calls:

```sh
python3 scripts/verify_submission.py
```

See [`submission/README.md`](submission/README.md), [`submission/docs/PROJECT.md`](submission/docs/PROJECT.md) and [`submission/docs/BENCHMARK.md`](submission/docs/BENCHMARK.md).

## `development/`

[`development/`](development/) holds the full working history: every script, experiment, test suite (367 Python tests, 27 frontend checks), intermediate benchmark and report produced while building the project. It is kept for transparency and reproducibility; it is not needed to run or assess the submission.

`submission/` was first generated from it with `development/scripts/build_submission.py ../submission --revision`, then trimmed to the modules the delivered app actually runs. The unused earlier pipeline (V4 coordinator and specialist agents, including the single-agent comparison) and the data-building tools remain in `development/scripts/`.
