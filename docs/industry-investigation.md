# Industry investigation pilot

## Status and purpose

The second specialist is implemented independently of the scientific investigator. It investigates possible European applications using documented problems, existing solutions, adoption constraints and organisation leads. It outputs hypotheses and stakeholder questions, not validated demand. A subsequent [coordinator](coordinator.md) adds selective routing and shared limits. The selective verifier, outreach and HTML interface remain pending.

The two roles differ in available evidence and required outputs. The scientific role reads funded-project objectives and academic participants. The industry role can read only its registered industry records; a vendor product page cannot be used as independent proof that customers want the proposed research.

## Evidence corpus

`data/industry_evidence.json` contains **13 typed notes from 9 primary sources**, inspected on **17 November 2026**, covering two sectors. This is a small curated pilot, not Europe-wide industry discovery coverage.

The notes are short assistant-authored factual paraphrases with conservative evidentiary limits. They are not verbatim publisher snapshots. Source URLs, publisher type, publication date when available, retrieval date, European location/scope and content hashes are retained. An evidence quote from this corpus reproduces the curated note, not an external publisher quotation. Company statements remain self-reported, and publication date is distinct from retrieval date.

| Source | Evidence role |
|---|---|
| [European Commission heat-pump overview](https://energy.ec.europa.eu/topics/energy-efficiency/heat-pumps_en) | Sector deployment barriers and adoption context |
| [Vaillant UK professional service](https://professional.vaillant.co.uk/for-installers/myvaillant-pro-service/) | Existing remote-service offering |
| [Vaillant UK gateway documentation](https://professional.vaillant.co.uk/for-installers/products/myvaillant-connect-159168.html) | Compatibility context; third-party access still unverified |
| [Vaillant Group release, March 2021](https://www.vaillant-group.com/news-stories/myvaillant-pro-online-diagnosis-ensures-even-more-reliable-heating-systems.html) | Historical vendor-described servicing problem and German organisation identity |
| [Finnish Forest Centre](https://www.metsakeskus.fi/en/open-forest-and-nature-information/quality-of-forest-resource-information) | Inventory reliability problem and method limitations |
| [EU Council release, June 2025](https://www.consilium.europa.eu/en/press/press-releases/2025/06/24/council-backs-new-monitoring-framework-to-boost-the-sustainable-management-of-forests/) | Dated forest-information problem context; no claim about legislation in force |
| [Arbonaut inventory service](https://arbonaut.com/products/forest-ecosystems/forest-inventories) | Existing service and reference-data requirements |
| [Arbonaut methods note, September 2026](https://arbonaut.com/blog/lidar-based-forest-inventory-methods) | Resolution/processing trade-offs described by the vendor |
| [Arbonaut contact page](https://arbonaut.com/contact) | Finnish organisation/contact lead, not purchasing interest |

No personal email addresses or phone numbers were imported. Company participation in CORDIS was inspected as a possible lead source, but is not ingested as evidence of market demand. Corporate identity, an existing product, a sector problem and willingness to buy are separate claims.

Sources do not update automatically in this prototype. Revisit primary pages, revise the notes and dates, update their hashes, then reindex. A fresh retrieval date does not make an old publication current. Historical releases remain dated; verify present-day needs and interfaces during stakeholder follow-up. No daily freshness or complete market coverage is claimed.

## Retrieval

The 13 note titles/texts were embedded using the existing `text-embedding-3-small` provider, with 1,536 dimensions. The cache is `runtime/industry_embeddings.json`. Initial indexing used 822 input tokens; unchanged reindexing creates zero new vectors. The optional trained query adapter remains disabled.

Semantic search filters to a covered sector and allowed evidence types. It returns at most one record per type, up to four records, so problem, solution and constraint evidence are all discoverable. This is a curated retrieval design, not proof of unconstrained discovery quality. An actual SQLite FTS5 BM25 mode is available for offline retrieval comparison. Both retrievers use the same records.

The industry tool rejects academic entity filters. Reads accept only 1-4 registered record IDs returned by that run's search. No arbitrary URL fetching, web search, messages or delegation tools are exposed. Local evidence was collected by source research before agent execution; autonomous live web discovery is not implemented.

## Agent workflow

Supply an explicit research task and commercial-investigation goal. The model chooses search/read/finish actions under the same lightweight JSON-dispatch approach as the scientific agent.

1. Select a covered sector and a focused search query. The `other` sector indicates no retained coverage.
2. Read the relevant records, usually as one bundle of problem, solution, constraint and organisation notes.
3. Generate at most one application hypothesis with a potential user and buyer, selected evidence IDs, adoption constraints, validation questions, unknowns and a next validation step.
4. Code checks evidence types, read membership and sector consistency, then attaches original curated notes with provenance. The model cannot substitute a product description for problem evidence.
5. Code always attaches `demand_validated: false` and a standard willingness-to-pay/budget question. Contacts and possible buyers remain hypotheses; no message is sent.

Defaults: eight model attempts, six tool calls, 90-second run deadline and at most one output correction, all counted within that run. Model/query requests receive the remaining timeout capped at 25 seconds. Local work is checked between operations, not preempted. Repeated searches stop; explicitly uncovered sectors stop after the first empty search. Incomplete evidence yields insufficient evidence, not an invented business opportunity. These are standalone per-role limits. During a coordinated run, the active shared budget additionally constrains all role calls; limits cannot be reset by delegation.

The role requires problem, existing-solution and adoption-constraint evidence before publishing an opportunity. This conservative gate suits the two pilot sectors; it may withhold worthwhile ideas elsewhere. Insufficient corpus coverage is not evidence that a research topic has no commercial potential.

## Commands

From the repository root, with the existing `.env`:

```sh
python3 scripts/industry_knowledge.py index
python3 scripts/industry_agent.py \
  --task "Low-power sensing and fault detection for heat-pump components" \
  --goal "Investigate European servicing applications and questions for stakeholder interviews" \
  --output runtime/industry_example.json
python3 scripts/evaluate_industry_agent.py
python3 -m unittest discover -s tests -v
```

Indexing new notes, semantic queries and generation make paid API calls. An offline retrieval check uses no provider:

```sh
python3 scripts/industry_knowledge.py search "forest inventory field measurements accuracy" \
  --sector forest_inventory --method bm25
```

The evaluator's default output is ignored `runtime/industry_development_run.json`, preserving tracked reviewed reports. Another machine can recreate the tiny embedding cache with `index`; no PyTorch or additional package is needed.

## Actual checks and limits

Frozen development scenarios cover heat-pump fault detection, few-label forest point-cloud learning and an unsupported medieval-music topic. All three mechanical cases pass. The covered cases use four generation calls and two tool calls each. The unsupported topic now uses one generation and one tool call. Initially it searched four times; the initial trace is retained, and a deterministic corpus-coverage stop removes those unnecessary calls.

All **45 unit/control tests pass**. New checks cover role filters, unseen IDs, evidence-type misuse, missing problem evidence, attributed paraphrases, demand status, uncovered topics and repeated searches.

The approximately **$0.00614** experiment cost includes indexing and all original empty-search calls. New deterministic fixes reuse exact provider replies, with no extra charge. Production code processed real captured OpenAI responses and ran real local tools. HTTP requests used the permitted curl transport because ordinary Python HTTP is restricted in the agent environment. Replay timings exclude network; no end-to-end latency claim is made.

Assistant review retains important qualifications:

- Heat-pump sector deployment barriers do not establish unmet demand for this specific sensing research. A named vendor is only a possible interview/partner lead; purchase interest is unknown.
- Forest methods must first check sensor observability, stand structure, reference data and the existing workflow. Few-label learning cannot be assumed to solve all acquisition limits or remove fieldwork.
- The generated forest questionnaire omitted a direct willingness-to-pay question; code now supplies a standard commercial-validation question for every opportunity.
- The source corpus is tiny and manually curated. Vendor claims are not independently verified, one organisation release is historical, and external stakeholder feedback is absent.

## Files and next milestone

- `data/industry_evidence.json`: source manifest and typed attributed notes.
- `data/evaluation/industry_cases.json`: frozen synthetic development cases.
- `scripts/industry_knowledge.py`: semantic/BM25 retrieval, indexing and role-scoped reads.
- `scripts/industry_agent.py`: bounded hypothesis investigation.
- `scripts/evaluate_industry_agent.py`: development runner.
- `tests/test_industry_agent.py`: role and evidence controls.
- `reports/industry_development.json`: final traces, checks and assistant review.
- `reports/industry_initial_development.json`: initial checks before the uncovered-sector stop.
- `reports/industry_embedding_build.json`: actual embedding build/cache evidence.
- `reports/industry_api_usage.json`: actual usage and list-price estimate.
- `runtime/industry_api_replay/`: local public payload/reply captures, without credentials, excluded from Git.

Both constructive specialists exist, and a subsequent [selective coordinator](coordinator.md) now chooses scientific only, industry only, both or clarification based on the request. Its routing cases were frozen before execution and its model/tool/delegation budget is shared across roles. Keep the single-agent baselines and equal evidence access for comparison. The verifier remains a separate later role; independent relevance/support review is still needed before L4 or market-validation claims.
