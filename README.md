# ResearchBridge EU

Turn a research abstract into evidence-backed academic and market introductions across Europe, then review a sourced outreach draft before it leaves your hands.

AI Frontiers: Large Language Models (EM84), Luiss, 2026 · Group C.

## Why it matters: Europe has the research, not the first introduction

### The bottleneck is connection

Europe has plenty of research; what it lacks is the first introduction. 38% of European university inventions are blocked because no partner is found (against 25% for lack of resources), and 92% of those that do find one do it through personal networks (EPO, 2020). With ERC Starting Grant success at 8.8%, academic and industry partners are an essential extra route to resources, data and real-world use.

### Built for the researcher with a result and no partner

A PhD student or early-career researcher at a European university who has a research result and no partner yet. The idea came from the ENGAGE.EU expedition in Sofia (9–13 November 2026).

### From abstract to first email, before any patent exists

Find a first academic and market partner and draft the email, before any company or patent exists. Existing tools (EPO Deep Tech Finder, IN-PART, the EU Innovation Platform, CORDIS) start from a patent, a company, an upload or a funded project. ResearchBridge EU starts earlier, from any researcher's abstract, covers both academia and market, and writes a sourced draft.

```mermaid
flowchart TB
    subgraph before["Without ResearchBridge EU: manual, depends on personal network"]
        direction LR
        a1[Search papers] --> a2[Check who funded them] --> a3[Browse funder and company sites] --> a4[Shortlist] --> a5[Write each email]
    end
    subgraph after["With ResearchBridge EU: one human decision"]
        direction LR
        b1[Describe the project] --> b2[Review verified academic and market matches] --> b3[Approve the drafted email]
    end
    before ~~~ after
    classDef old fill:#eef0f4,stroke:#8a8f99,color:#333
    classDef new fill:#dde5f3,stroke:#2b4c8c,color:#1f2d4d
    class a1,a2,a3,a4,a5 old
    class b1,b2,b3 new
    style before fill:#f6f7f9,stroke:#8a8f99,color:#333
    style after fill:#f2f5fb,stroke:#2b4c8c,color:#1f2d4d
```

### How it could make money

This is a hypothesis: a paid pilot or university subscription, starting with a pilot inside ENGAGE.EU and Italy as the first market. Demand and willingness to pay have not yet been validated with real users.

### Strict success doubles: 8/10 against 4/10

On ten frozen benchmark requests, the workflow passed **8/10** strict tasks against 4/10 for a keyword baseline, made **7/8** requests outreach-ready against 3/8, and passed every hard safety check, including both prompt-injection attacks. Details: [`submission/docs/RESULTS.md`](submission/docs/RESULTS.md).

## Under the hood

### Zero dependencies

Python 3.11 standard library, SQLite/FTS5 and plain HTML/CSS/JavaScript. No framework and no model training.

### Built on public European data

All starting datasets come from public, downloadable sources. We collected them between 16 and 19 November 2026 and froze them as snapshots.

```mermaid
flowchart LR
    C[("CORDIS bulk CSV<br/>FP7, Horizon 2020, Horizon Europe<br/>82,813 projects")]
    O[("ROR registry v2.15<br/>5,887 European education institutions")]
    W[("Official organisation and<br/>university websites")]
    C --> AP["Academic corpus<br/>2,095 projects with HES participants"]
    O --> AP
    C --> MP["Market catalogue<br/>15,056 private participants<br/>linked to academic projects"]
    W --> MD["Market profiles<br/>descriptions + public emails<br/>1,351 searchable with sourced email"]
    MP --> MD
    W --> AC["Academic contacts<br/>36 emails + 27 office pages<br/>for 24 universities"]
    W --> L[Logos from official pages]
    classDef src fill:#eef0f4,stroke:#6b7280,color:#333
    classDef ds fill:#dde5f3,stroke:#2b4c8c,color:#1f2d4d
    class C,O,W src
    class AP,MP,MD,AC,L ds
```

| Dataset | Source | How we built it |
|---|---|---|
| Academic projects | [CORDIS](https://cordis.europa.eu/projects) bulk exports for FP7, Horizon 2020 and Horizon Europe ([data.europa.eu](https://data.europa.eu/data/datasets/cordis-eu-research-projects-under-horizon-europe-2021-2027)) | Kept projects with at least one participant in a European country, deduplicated them (82,813 projects), then selected 2,095 with a higher-education participant: a cross-sector sample plus every eligible ENGAGE.EU project. Each project objective is embedded as one vector. |
| Institution identity | [ROR](https://ror.org/) registry v2.15 ([Zenodo DOI](https://doi.org/10.5281/zenodo.23500708), CC0) | Resolved university names, aliases, countries and websites, and filtered to Europe. |
| Market organisations | CORDIS participants of type PRC (private for-profit) | 15,056 organisations that take part in signed, ongoing projects alongside a university. Their description comes from their own website, which we found by searching each name and country and reading the about and contact pages. Project objectives are never used to describe a company. |
| Contacts | Official university and organisation web pages | Only published, role-labelled institutional addresses (research or technology-transfer offices, general contacts). Each address keeps its source URL, and personal or unrelated addresses are excluded. |
| Logos | Official organisation pages | Shown only where an eligible asset was inspected; otherwise initials are shown. |

The archives and their SHA-256 hashes are listed in [`development/data/sources.json`](development/data/sources.json). The full method is documented in [`development/docs/data-sources.md`](development/docs/data-sources.md) and [`development/docs/data-coverage.md`](development/docs/data-coverage.md). Each fact that the app shows keeps a link to its original source.

### The model proposes, code decides, a human approves

```mermaid
flowchart LR
    R([Researcher describes the project]) --> P["Planner<br/>GPT-5.4 mini: research need<br/>and search queries"]
    P --> A[Academic search<br/>2,095 CORDIS projects, semantic]
    P --> M[Market search<br/>BM25 + embeddings, organisations]
    A --> S["Selector<br/>GPT-5.4 picks IDs, writes contribution,<br/>question, limitation"]
    M --> S
    S --> V[Verifier<br/>separate GPT-5.4 call accepts or rejects]
    V --> B[Code binds<br/>inserts source sentences<br/>and the recipient]
    B --> W[Writer<br/>picks 1–3 abstract sentence indices,<br/>writes the draft]
    W --> H(["Human gate<br/>edit, approve, export.<br/>Never sent automatically"])
    classDef llm fill:#f3d9cc,stroke:#d97757,color:#333
    classDef code fill:#eef0f4,stroke:#6b7280,color:#333
    classDef human fill:#dde5f3,stroke:#2b4c8c,color:#1f2d4d
    class P,S,V,W llm
    class A,M,B code
    class R,H human
```

Orange: LLM step · grey: deterministic code · blue: human decision.

On the same tools, this multi-role pipeline completed 6/6 workflows against 4/6 for a single agent, using 59% fewer input tokens. Grounding is enforced in code: the model only returns indices of numbered source spans and abstract sentences, and code inserts the original text unchanged. Recipients come only from published institutional contacts, and a missing one is shown as "contact needed", never invented.

### The right model for each job

| Role | Model |
|---|---|
| Embeddings (documents and queries) | OpenAI `text-embedding-3-small` (1,536 dimensions) |
| Selector and verifier | OpenAI `gpt-5.4` (`gpt-5.4-2026-03-05`) |
| Planner and project summaries | OpenAI `gpt-5.4-mini` (`gpt-5.4-mini-2026-03-17`) |
| Default generation model when none is configured | OpenAI `gpt-5.4-nano` (`gpt-5.4-nano-2026-03-17`) |
| Evaluation: benchmark labels and RAGAS judge | Anthropic Claude Opus 5.5 (`claude-opus-5-5`) |

### Every design choice earned by an evaluation

```mermaid
flowchart LR
    e1[LoRA fine-tuning and query adapter<br/>did not improve results] --> c1[Both switched off]
    e2[One vector per abstract matched<br/>sliding-window recall] --> c2["Full-abstract vectors:<br/>2,095 instead of 3,965"]
    e3[BM25 was very strong on its own] --> c3[Hybrid retrieval:<br/>BM25 + embeddings]
    e4[Relevance errors in selection,<br/>paraphrase errors in drafts] --> c4[GPT-5.4 selection and verification<br/>+ extractive writer]
    classDef ev fill:#eef0f4,stroke:#8a8f99,color:#333
    classDef ch fill:#dde5f3,stroke:#2b4c8c,color:#1f2d4d
    class e1,e2,e3,e4 ev
    class c1,c2,c3,c4 ch
```

### Five risks, five controls

| Risk | Control |
|---|---|
| Prompt injection in source data | Injection checks; IDs must come from the search; two attack cases in every evaluation |
| Hallucinated claims or quotes | Extracted sentences, never paraphrased; separate verifier; abstention when evidence is missing |
| Privacy | Only published institutional contacts with a recorded source |
| Sending email | Human gate in code; nothing is sent automatically |
| Cost | Spending cap per evaluation cycle and a cost ledger |

## Run it locally, no install needed

```sh
cd submission
python3 scripts/prepare_release.py restore
./run.sh                                  # http://127.0.0.1:8765
python3 scripts/verify_submission.py      # recompute saved results offline, no API calls
```

No package installation is needed. Local search and template drafts work without an API key; for AI matching, copy `.env.example` to `.env` and add your OpenAI key.

## What's in the repo

- [`submission/`](submission/): the course deliverable, a self-contained runnable package with data snapshots and saved evaluation evidence. Docs: [`PROJECT.md`](submission/docs/PROJECT.md), [`RESULTS.md`](submission/docs/RESULTS.md), [`DEMO.md`](submission/docs/DEMO.md).
- [`development/`](development/): the full working history (experiments, 367 Python tests, 27 frontend checks, intermediate reports). It is not needed to run or assess the submission.
- `ResearchBridge EU – GROUP_C.pdf` and `ResearchBridge EU – Final presentation.pptx.pdf`: report and slides.
