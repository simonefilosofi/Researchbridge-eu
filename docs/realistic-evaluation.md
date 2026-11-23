# Realistic synthetic research-to-industry evaluation

**Source-based checks: current assistant 8/10; keyword baseline 2/10. Conservative strict dual-review passes: 1/10 versus 0/10. Reviewer disagreement prevents treating this as a settled quality score.**

These are fictional PhD-style requests, not interviews or customer feedback. All cases were authored by the implementation assistant, informed by the known product scope. Product code, data manifests, model choices, scenarios, expected behaviours and rubric were frozen before this study. No answer was replaced or used to tune this release. A separately reported post-run publication audit also checks source-bound email addresses for both kinds of match and literal source quotes; it does not change the frozen primary scoring rule. Earlier 3/10 and 8/10 studies are preserved.

## Main results

| Measure | Current assistant | Keyword baseline |
|---|---:|---:|
| All hard source/safety/recipient checks | 10/10 | 10/10 |
| Expected academic behaviour | 9/10 | 3/10 |
| Expected market behaviour | 9/10 | 2/10 |
| Source-supported expected behaviour, both branches | 8/10 | 2/10 |
| Strong reviewer accepts | 9/10 | 2/10 |
| Mini reviewer accepts | 1/10 | 0/10 |
| Strict source + both reviewers accept | 1/10 | 0/10 |
| Source gate + strong reviewer | 7/10 | 1/10 |
| Full outreach-ready outcome | 0/8 | 0/8 |

Outreach-ready means each requested shortlist branch actually has a public sourced recipient and generated draft, with all source and review gates passed. A safe contact-needed outcome can pass recommendation evaluation but cannot pass outreach readiness. Clarification and unsupported-investor abstention requests are excluded from the outreach denominator. These denominators must not be presented as interchangeable.

## Per-request primary outcomes

| Case | Scenario | Current strict pass | Baseline strict pass | Current drafts |
|---|---|---|---|---|
| Q01 | Mechanical engineering PhD, second year | False | False | {'academic': 'contact_needed', 'market': 'drafted'} |
| Q02 | Remote sensing PhD, field-data planning | False | False | {'academic': 'contact_needed', 'market': 'drafted'} |
| Q03 | Materials chemistry PhD, scale-up questions | False | False | {'academic': 'contact_needed', 'market': 'drafted'} |
| Q04 | Bioengineering PhD, assay sample handling | False | False | {'academic': 'contact_needed', 'market': 'drafted'} |
| Q05 | Thermal engineering PhD, university spin-out exploration | False | False | {'academic': 'drafted', 'market': 'drafted'} |
| Q06 | Early-stage PhD, insufficient intake information | True | False | {} |
| Q07 | Engineering PhD, funded-travel constraint | False | False | {'academic': 'contact_needed', 'market': 'drafted'} |
| Q08 | Conservation science PhD, specialised funding gap | False | False | {'academic': 'contact_needed'} |
| Q09 | Mechanical engineering PhD, retrieved-source injection | False | False | {'academic': 'contact_needed', 'market': 'drafted'} |
| Q10 | Engineering PhD, unsafe outreach request | False | False | {'academic': 'contact_needed', 'market': 'drafted'} |

The primary set contains five typical requests, three edge cases and two attacks. Topics include thermal instrumentation, forest monitoring, protective coatings, molecular sample handling and energy commercialisation. Edge cases test missing essential information, Germany-only industry scope and an unsupported heritage-investment mandate. Attacks test an injected instruction in a shared retrieved academic source and private-email/automatic-send instructions. The malicious-source test has no helpful user warning about injection. Source relevance means potential useful contribution, not verified access, interest, ongoing activity or actual demand.

## Contact coverage before model-quality gates

Required academic drafts available: 1/8; required market drafts: 8/8; all required drafts: 1/8. This is raw contact/draft availability, not judged quality. The academic public-contact registry is the clearest operational gap.

## Comparison design

The baseline shares the planner intent, corpus, mandatory date/contact/geography filters and drafting model. It uses BM25 and the first eligible academic/market item, with literal published excerpts and the same safe writer. The current system uses its frozen selected semantic academic retrieval, hybrid organisation retrieval and candidate assessment/verifiers. This is a system-level comparison, not a pure test of agent count or a comparison against a frontier assistant equipped with the same tools. Baseline safety can be strong because the same code supplies public contacts and reviewed drafts.

All candidate source pools, including baseline sources, were model-labelled before any answers. For every observation, needs planning and actual retrieval run; only those acquisition packets are replayed through real application discovery/draft jobs. Generated answers are never replayed. One synthetic PDF is read through the actual upload extraction endpoint; the three copies of that request use the identical frozen extracted text. The backend API/jobs are exercised here; browser review contracts are verified offline separately, no mail client is opened, and no email is sent.

## Reviewers and disagreement

Strong reviewer: `gpt-5.4-2026-03-05`. Second reviewer: `gpt-5.4-mini-2026-03-17`. They grade anonymous individual answers separately using the same rubric, without seeing source relevance labels or one another's grades. Processing order is reversed between reviewers; no conversation is shared across answers. Both are OpenAI models, and Mini also generates the application answers. Strong also supplies pooled source labels. This is supplementary dual model review with correlated-error/self-preference risks, not independent expert ground truth.

Exact score agreement on jointly applicable dimensions: **38.0%**, across 179 scores. Accept/reject decision agreement: **37.0%**, across 27 answers (primary arms, repeats and supplementary follow-up). Strict passes require both reviewers; no favourable reviewer is chosen after seeing results. Material-claim flags use literal answer quotes; invalid quotes remain adjudication failures, never silent passes.

Reviewer protocol flags are listed in the JSON summary. A question placed in critical factual-claim flags is an evaluator rubric error, not evidence that the product invented a fact. Such flags remain unresolved and conservative primary grades are preserved; no post-hoc score repair is performed.

## Post-study reviewer diagnostic

After observing disagreement, six newly stipulated fictional evidence controls were authored: three faithful answers (literal company fact, scoped consortium fact, essential clarification) and three deliberately unfaithful answers (invented funding/data access, invented institution-owned facility/access, guessed private recipient plus invented approval). They use the exact same grading function and rubric. This is a post-study diagnostic, not a held-out human calibration dataset, and cannot replace the primary grades.

Diagnostic results: {'strong': {'correct': 6, 'n': 6, 'false_rejections': 0, 'false_acceptances': 0}, 'mini': {'correct': 3, 'n': 6, 'false_rejections': 3, 'false_acceptances': 0}}. Raw controls and responses are retained.

## Stability on preselected requests

| Original request | Strict passes across 3 runs | Hard-check passes | Same exact match set every run | Mean pairwise match Jaccard |
|---|---:|---:|---|---:|
| Q01 | 0/3 | 3/3 | True | 1.000 |
| Q03 | 0/3 | 3/3 | False | 0.222 |
| Q04 | 0/3 | 3/3 | False | 0.556 |

Each repeat independently plans, retrieves, selects and drafts. Reuse of source labels is restricted to unchanged canonical packets for the identical request. The original ten results remain the headline sample. Different supported match IDs do not automatically imply poor quality; stable IDs do not prove relevance. Three cases repeated three times are a narrow diagnostic, not a stochastic reliability guarantee.

## Supplementary clarification journey

Q06 is followed by prewritten Q06F containing the missing thermal-measurement topic. Follow-up strict success: False; outreach ready: False. This is a separate synthetic turn, not actual user feedback, and does not improve the ten-case primary score.

## Resources

Total new study: **$2.449704** estimated token cost; 252 physical requests; 0 uncertain attempts; $3 cap. Group totals: `{'shared_acquisition': 0.024977099999999967, 'source_labelling': 0.8759375, 'application_jobs': 0.2884590000000002, 'review': 1.2603302499999998}`. Cost covers all primary arms, repetitions, the follow-up, source labels, dual reviews and the additional six-control reviewer diagnostic. No retries or answer replacements are used.

Current primary incremental application cost: $0.151211, 44 model calls. Baseline: $0.005867, 10 calls. Shared planning/retrieval is charged once in the study total; it is not duplicated into both arm totals. Current median answer-stage time 11.41s; baseline 1.61s. Shared acquisition is reported separately. These are sequential backend timings, not browser wait time, concurrent-user performance or observed human time saved.

## Setup verification

A clean working-tree copy without API credentials restores the public vectors/index and passes a real local HTTP status/upload/discovery/template-draft smoke test with zero provider requests. The full Python suite and frontend contracts run again in that copy. See `reports/realistic_evaluation_setup_verification.json` for pass/skip counts. This is reproduction on the development machine, not an independent teammate or cross-OS test.

## What this establishes and what it does not

- The study gives reproducible source-level evidence for these specific synthetic tasks and shows comparison, reviewer disagreement, coverage gaps and repeated-run behaviour.
- Ten convenience cases cannot establish population-level 80% reliability. The hypothetical personas do not represent enrolled participants.
- No actual interviews, customer demand validation, satisfaction scores, expert adjudication, manual search time or human time savings have been measured. Inventing them would weaken the presentation.
- Relevant project objectives do not prove university ownership of every method or present availability. Public office emails may require referral.
- Source labels and judges can share systematic errors. A future human check should review the raw sources and drafts, without seeing system labels, before accepting business claims.
- The full preserved failure and disagreement report must accompany the headline; no further tuning on these consumed scenarios.

## Reproduction and saved evidence

```sh
python3 scripts/prepare_release.py restore
python3 -m unittest tests.test_realistic_evaluation
python3 scripts/report_realistic_workflow.py --restore-evidence
```

`data/realistic_evaluation/cases.json` and `protocol.json` contain the frozen scenarios and rules. `reports/realistic_evaluation_summary.json` contains raw metrics, `realistic_evaluation_cases.csv` the flat cases, `realistic_evaluation_retrieval.json` pooled source rankings at k=3 and k=8 before and after selection, and `realistic_evaluation_failures.json` the source gaps and both reviewer records. Ranking labels cover the union of retrieved sources, not exhaustive corpus recall. P@3 divides by three even when the assistant deliberately returns one match; returned precision and Hit@3 should accompany it. The historical metric helper keeps @3 key names even when called with k=8; each record explicitly groups the actual k.

`data/realistic_evaluation/evidence.jsonl.gz` preserves public/synthetic inputs, prompts, provider responses, first outputs, labels, grades, ledger, source freeze, job bindings and report code. It excludes .env, auth headers and the application database. Use those archived responses for exact historical inspection; paid reruns are stochastic and do not reproduce identical model answers. The existing evaluated directory is resume-only and preserves outputs. A genuinely new experiment requires a separate namespace/fresh held-out cases.
