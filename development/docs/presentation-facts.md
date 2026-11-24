# ResearchBridge EU presentation facts

## Latest market corpus gate — 18 November 2026

Description quality and identity review determine matching eligibility; email availability only determines contact readiness. Keep all 5,705 description candidates, including 1,086 without email. Preserve 398 email-only records in enrichment and exclude them from retrieval. The first selected corpus has 28 inspected descriptions; 12 inspected identities and 5,665 other description leads remain pending. Three contact states support reviewed email, an official page/form, or further contact research. Emails are metadata outside passage text, no recipient is approved automatically, and no new dense embeddings or production integration were added. See [selection policy, data files and verification](market-corpus-selection.md).


## Latest full remaining-name research pass — 18 November 2026

All 15,016 records outside the existing 40 inspected profiles received a named web-search attempt; 1,256 temporary search failures were retried. Consolidation now yields description leads for 5,705 candidate records and public email leads for 5,017. This includes unreviewed website matches; inspected coverage remains 40 profiles. Public emails remain unestablished for 10,039 records and descriptions for 9,351, with every gap retained. All candidates keep the source-listed current-project portal form fallback. No guessed emails, automatic approvals, new embeddings, production RAG integration or real sending were added. See [method, final counts, full queue and limitations](market-contact-research-v2.md).


## Latest market contact research — 18 November 2026

The source-backed market snapshot now has 40 inspected profiles, 41 role-labelled email routes and one official-form fallback. A bounded website collection plus targeted research yields combined description evidence for 1,120 candidates and public email evidence for 683, including unreviewed extraction. The full 15,056-record queue distinguishes 13,037 records still needing website discovery, 822 unresolved source-site fetches, 1,157 unreviewed website observations and 40 inspected profiles with gaps. These are not completed or fully recommendation-ready profiles for the whole pool. All links remain audited against the dated academic-project rules. No dense embeddings or production market-agent integration have been added. See [research, coverage and outstanding checks](market-contact-research.md).


## Fine-tuning — presentation-ready negative result

**Slide message:** Lower training loss did not make the verifier better, so we rejected the adapter.

| Measure | Before local LoRA | After selected adapter |
|---|---:|---:|
| Correct constrained labels | 8/24 | 8/24 |
| Macro-F1 | 0.256 | 0.167 |
| Supported recall | 2/8 | 0/8 |
| Unverified recall | 0/8 | 0/8 |
| Contradicted recall | 6/8 | 8/8 |

**Setup:** Local CPU, SmolLM2-135M-Instruct, LoRA rank 8 on final-four-layer query/value projections; 61,440 trainable parameters. Thirty source projects split into 18 training, four validation and eight test projects: 54/12/24 balanced synthetic examples. Fixed three epochs and 162 updates; checkpoint chosen by validation before test scoring. This is an offline verifier subtask experiment, not a Nano fine-tune or whole-agent comparison.

**Speaker notes:** All trained checkpoints scored below the untuned validation baseline. The selected epoch-1 adapter predicted contradicted for every test case under the frozen label-likelihood scorer. Zero false-supported labels therefore reflect class collapse, not better verification. Training loss fell over the three epochs, but the lower-loss final checkpoint was not selected. Free-generation diagnostics remained unreliable.

**Decision:** Keep the adapter disabled and Nano unchanged. No further recipe was chosen using these consumed test results.

**Limits and cost:** Tiny model; assistant-curated synthetic labels, shared construction styles and no independent expert/rationale grades. Primary metrics use constrained labels, not free-generation accuracy; scoring can be tokenisation-sensitive. Paid API and hosted GPU costs were $0; the measured run phase took 154 seconds, excluding setup/downloads. All 225 tests pass. [Full report](verifier-finetuning-experiment.md), [machine-readable results](../reports/verifier_finetuning_experiment.json), [frozen protocol](../data/expanded/verifier_finetuning_protocol.json).

The sections below describe the earlier frozen experiments; their results remain unchanged.


## Nano versus Mini — presentation-ready results, 18 November 2026

**Slide message:** Model size alone did not determine end-to-end reliability in our agentic prototype. We retained Nano because it completed more workflows at lower measured cost; Mini handled one additional controlled claim correctly.

| Measure | Nano | Mini |
|---|---:|---:|
| Discovery and selected review completed | 3/3 | 1/3 |
| Controlled source-based claim labels matching the protocol | 5/6 | 6/6 |
| Supplementary Mini judge accepted discovery outputs | 3/3 | 1/3 |
| Arm API cost, excluding supplementary judging | $0.02394469 | $0.05093595 |

**Setup:** The expanded application at commit `5601488` was frozen. Both models used the same corpus, prompts, source controls, tools, output allowances and execution limits. Three fresh requests ran once per model. Six controlled claims used identical source packets and predeclared labels. End-to-end searches could differ because the models selected their own actions.

**Failure examples for speaker notes:** Mini found the relevant water-monitoring project but finished before reading it; a technology-transfer response contained conflicting read/finish messages and was rejected. Nano incorrectly left an explicit battery target unverified, confusing a stated ambition with an achieved result. No failed run was replaced.

**Suggested wording:** “The stronger model matched all six controlled claim labels, but that did not translate into better workflow completion under our fixed agent contract. We therefore kept the cheaper Nano configuration. Mini used only for verification remains an untested variant.”

**Limitations to state:** This is a small curated development comparison, one attempt per case/model, not general accuracy or statistical evidence of superiority. Mini graded both arms, so its scores are supplementary and may carry model/provider bias; no independent human grades exist. Do not combine controlled-claim labels, workflow completion and judge acceptance into one accuracy percentage. The judge’s wrong_scope flags on Mini’s empty outputs were imprecise; actual intake routes were correct.

**Cost and evidence:** The complete experiment cost $0.10029814 across 71 provider requests, including $0.02541750 for supplementary judging. Earlier experiments are separate; costs are token-price estimates, not invoices. All 221 offline tests pass. No fine-tuning or production switch occurred. [Methods and retained failures](generation-model-comparison.md), [machine-readable results](../reports/generation_model_comparison.json), [frozen protocol](../data/expanded/model_comparison_protocol.json), [assistant source audit—not independent human review](../reports/generation_model_comparison_assistant_audit.json).

The sections below retain earlier dated milestones; their test counts and scores describe those earlier stages.

## Latest focused evidence check — 18 November 2026

The expanded prototype now distinguishes requested attributes from source-stated work and reviews material parts of mixed claims. Two fresh discovery probes completed; controlled verification matched 5/6 predeclared labels, including both missing-attribute cases. One numeric contradiction remains mislabelled, and supplementary Mini grades contain inconsistencies. All 218 tests pass. New API cost: $0.06198999. This is a focused development checkpoint, not perfect verification or a new general accuracy score. See [implementation, results and limits](evidence-qualification.md).


## Latest reliability check — 18 November 2026

The expanded planners now select only source IDs returned by their own searches. A fresh eight-case development regression passed 8/8 structural outcomes; all six selected reviews completed. A separate Mini judge accepted 7/8 outputs. The academic output imported an unsupported durability attribute from the user request, and the verifier missed it. All 212 tests pass. The new run cost $0.06741829. These are curated development results, not general accuracy or an L4 superiority claim. See [source-selection implementation, grades and retained failure](source-selection-regression.md).


Snapshot date: 18 November 2026. ResearchBridge EU connects European academic research with possible scientific collaborators and industry applications, using source-grounded investigation and human-reviewed outreach. It investigates market potential; stakeholder feedback is required for actual market validation.

## Data coverage and implementation status

| Layer | Coverage | Current use |
|---|---|---|
| Full local catalogue | 82,813 project records | Lexical search; includes historical and scheduled projects |
| Evaluated V4 semantic corpus | 250 projects, 477 passages | Embedded; default baseline profile |
| Expanded ENGAGE-inclusive corpus | 2,095 projects; 2,095 full-abstract vectors | Active with `--profile expanded`; 3,965 window vectors retained for comparison |

The expanded corpus contains 984 distinct higher-education institution-name/country pairs across 41 countries and territories. These source categories include education bodies beyond universities and can contain separate institutional entries; **984 is not a verified count of unique universities**. All ten institutions listed by ENGAGE.EU are represented, with St.Gallen identified separately as an associated higher-education partner. There are 104 unique eligible alliance projects; per-university totals overlap. See [ENGAGE coverage and sources](engage-university-coverage.md).

The broad ROR inventory has 5,887 active European education-institution records. This identity inventory is broader than the institutions linked to projects in the expanded corpus. Do not combine these different denominators.

## What each project provides

CORDIS records retain project ID, title, acronym, programme, objective/description, keywords where supplied, scheduled dates, source-reported status, source update date and official URL. Participation records retain organisation IDs/names/countries, organisation type, coordinator/participant role, ended flag and candidate ROR matches. Candidate ROR matches are unverified.

Descriptions resemble project abstracts or proposal summaries. They generally describe intended work, not demonstrated findings. They may explain the problem, objectives, approach and expected contribution; specificity varies. Some records describe fellowships or research programmes rather than one experiment. Full papers, named researchers, laboratory details, budgets, contact addresses and accessible resources are not systematically retained per project.

## Description length measured on the expanded corpus

| Measure | Words |
|---|---:|
| Descriptions measured | 2,095 |
| Mean | 260.1 |
| Median | 267 |
| Middle 50 percent | 248–281 |
| Minimum | 80 |
| Maximum | 516 |

1,950 descriptions, approximately 93%, contain 200–399 words. Counts use whitespace-separated tokens in each full source objective. See [machine-readable measurements](../reports/corpus_description_statistics.json).

The 3,965 passages are chunks of those descriptions, using 220-word windows and 35-word overlap, with shorter final chunks. They are **not 3,965 additional documents**. Chunking preserves source wording, character offsets, hashes and provenance; it does not add information. The median description is roughly a few paragraphs, not a full paper.

This supports initial topic discovery and candidate matching. Detailed technical compatibility, proven results, dataset access and collaboration readiness require richer sources or direct confirmation. A useful next enrichment is official project/lab pages, publications and deliverables for shortlisted candidates.

## Freshness and scheduled ongoing status

The retained catalogue was built on 16 November 2026. The expanded cohort's eligibility date is 18 November. Selection requires a scheduled start date already reached, an end date not yet passed, SIGNED status, a nonempty objective and a non-ended HES participation. **Scheduled ongoing — actual activity unverified** is the appropriate presentation wording. This is a transparent eligibility rule, not certainty that the team is currently working or accepting partners.

Selection on 18 November did not download fresher upstream project records. Individual descriptions may have older update dates. Monthly refresh capability exists, but automatic scheduling is not activated; status currently reports no live refresh run in the default refresh state. Curated industry evidence requires separate source review.

## Agentic contribution and human control

The L4 coordinator conditionally delegates scientific collaboration and industry investigation to distinct roles with different evidence scopes. A selected verifier assesses proposal claims against retained sources. Findings distinguish evidence, hypotheses and unknowns. The user selects a proposal, confirms a recipient, edits the message, and approves the exact recipient/subject/body version before mock submission. Editing invalidates approval. No real email is delivered.

The default V4 industry pilot supports heat-pump servicing and forest inventory; the optional expanded profile adds three bounded themes listed below. Fifteen proposed themes have academic selection preparation, including those two; the thirteen additions are batteries/storage, circular materials, manufacturing/robotics, diagnostics/imaging, biotechnology, agriculture/food, water, climate adaptation, mobility, cybersecurity, digital infrastructure, space/Earth observation, and cultural heritage. **They are not thirteen newly operational industry services.** See [coverage expansion](coverage-expansion.md).

## Evaluation figures to present with their definitions

| Final six-case measure | Same-tools single agent | Selective L4 |
|---|---:|---:|
| Technical completion | 5/6 | 6/6 |
| Requested workflow or appropriate clarification/gap | 4/6 | 6/6 |
| Supplementary separate-model acceptable | 4/6 | 5/6 |

All four applicable selected L4 reviews completed. Generation, embeddings and supplementary judging across the V4 development/final evaluation cost $0.35500739; browser QA uses a separate ledger. These are small curated samples and different metrics: neither workflow completion nor model acceptance establishes verified general accuracy or market validation. Human quality grades remain pending. See [complete evaluation evidence and limitations](release-evaluation-v4.md).

V4 is frozen as an archived working-tree snapshot authorised by the user. Its original final cases are consumed. The expanded corpus has a separate fresh retrieval experiment and development checks, and cannot inherit V4's scores. An earlier synthetic query-adapter experiment improved only one of forty test ranks and remains disabled; do not claim successful encoder fine-tuning.

## Suggested presentation wording

> We built an agentic research-to-industry prototype with a broad European project catalogue and an evaluated semantic RAG pilot. We also indexed a larger optional corpus of 2,095 scheduled-ongoing project descriptions, including all ten ENGAGE.EU institutions. These descriptions average about 260 words and support initial discovery; shortlisted opportunities require deeper evidence and human confirmation. Outreach remains editable and explicitly approved, with mock delivery for the course prototype.

## Academic contact enrichment after the V4 evaluation

A separate enrichment pass researched 24 universities, including all ten ENGAGE.EU institutions, and stored 36 selected public email routes plus 27 official page routes. Twenty-two have an email route; two have page-only fallbacks. Existing ETH/Helsinki evidence remains separate. These are mostly research, innovation or alliance offices, with a few specialist units, not verified project investigators. Routes are exact-institution-linked and topic-scoped, with source retrieval dates and recheck requirements. The app loads the additions after a backend restart. This does not expand the semantic corpus, alter V4 benchmark scores or establish coverage for all institutions. See [contact research](academic-contact-research.md).

## Expanded experiment results

The optional **expanded profile is now implemented and indexed**: 2,095 projects, using one full-abstract vector per project, and 25 industry evidence notes across five bounded themes. Run `python3 scripts/web_app.py --profile expanded`; the default remains the evaluated V4 baseline. The expanded variant does not inherit V4 quality scores. All **212 tests pass**. See [embedding comparison and expanded integration results](embedding-strategy-results.md).

On 32 fresh synthetic known-project recovery queries, full abstracts and sliding windows both recovered 29/32 target projects in the top five; BM25 recovered 32/32. Full abstracts use 2,095 rather than 3,965 vectors. The optional query adapter remains disabled: it did not improve validation. The full expansion experiment cost $0.08157014; browser QA uses a separate ledger. Human content grades and teammate reproduction remain open.

The five industry themes are heat-pump servicing, forest inventory, hybrid-team/HR workflows, research commercialisation/co-creation, and science-policy brokerage. The 15 corpus-selection themes are a broader sampling plan, not 15 fully supported industry services. The expanded system received development checks, including retained failures and later targeted fixes; it has no new independent final architecture benchmark. Source-based verifier judgments can be wrong and require review.

The final restarted science-policy browser investigation remained incomplete: the model invented an existing-solution record ID rather than selecting the returned Commission record. The read guard blocked it. Retain this as an end-to-end reliability failure, not a retrieval miss or a successful run.
