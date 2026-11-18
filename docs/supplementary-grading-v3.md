# Supplementary source-based model grades for v3

## What these grades are

The user selected a separate model as a supplementary judge. Twenty saved investigation outputs were graded in fresh API contexts, with generator/architecture identities and costs withheld. Each input included the original task, required behaviours, prohibited claims, the original six-dimension 0–2/NA rubric and the full retained source bundle. Reference witness IDs and expected-route labels were not supplied as model instructions. Sources are the frozen retained records, not live verification of current world facts.

The judge is a model, not an independent human. All models use the same provider and may share biases. Blinding labels does not remove stylistic clues, factual errors or rubric misunderstandings. These results must not be presented as independent-human validation, product accuracy or the final benchmark. A source-supported project plan is not proof of delivered software, access or collaborator interest; an industry hypothesis is not market validation.

The scoring rule was fixed before judging: required behaviours met, no critical failure, no applicable zero, mean applicable score at least 1.5, with NA reasons required and ambiguous references sent to adjudication. Raw judgments and deterministic acceptability calculations are retained separately. No manual score correction or successful-output replacement was made.

## Both judging passes

| Judge | Arm | Valid / attempted | Raw acceptable | Raw unacceptable | Invalid/unresolved |
|---|---|---:|---:|---:|---:|
| GPT-4.1 mini | A0 | 8/10 | 4 | 4 | 2 |
| GPT-4.1 mini | A1 | 9/10 | 5 | 4 | 1 |
| GPT-5.4 mini | A0 | 10/10 | 7 | 3 | 0 |
| GPT-5.4 mini | A1 | 10/10 | 7 | 3 | 0 |

These are **raw model decisions**, not adjudicated quality rates. The first round produced missing required scoring reasons in D07 A0/A1 and D08 A0. Its errors also included assigning zero to the clarification dimension precisely because clarification was unnecessary, contrary to the rubric's applicability rule.

The first round was preserved. Before the second round ran, it was declared a post-hoc evaluator-reliability check prompted by those problems. The second model saw exactly the same system prompt, task, answer, rubric, behavioural criteria, source texts and output schema. Only the model and the explicit non-reasoning setting required by that model differed. Neither judge received the other's scores or reasons. It is not a new preregistered primary benchmark, and it does not erase the first round.

The models agree on acceptability for fourteen of seventeen outputs for which both produced valid assessments. Agreement is not correctness: they can share applicability mistakes. The second judge's seven acceptable cases per architecture must not be called 70% accuracy or evidence of an architecture tie.

## What requires adjudication

1. **Clarification handling:** second-judge D07 A1 explicitly says the requested behaviours were met and that asking for the medical-AI sub-area is appropriate, but assigns task-fit zero for not giving a shortlist. It also awards full evidence/citation scores to an answer with no factual recommendations, rather than reliably using NA. This is an internal rubric conflict.
2. **Coverage-gap handling:** both judges penalise several D09/D10 answers for absent recommendations/citations. The normalised output includes `coverage_gaps: ["industry"]`, but it lacks a human-readable explanation distinguishing corpus coverage from market absence. Adjudication must separate a real explanation/usability deficiency from an inappropriate demand to invent evidence for uncovered sectors.
3. **Failure versus clarification:** A0 D05/D10 are tool-input failures, not underspecified user requests. Positive clarification scores that interpret the internal query-length error as missing user information should not be accepted without review.
4. **Source interpretation:** inspect the scientific next steps for implied access to planned resources, and the forest-industry application for conflating training labels, field calibration and independent validation observations. The models often score these highly; their confidence is not a replacement for source comparison.

These are assistant diagnostic flags, not replacements for model scores or independent human adjudication. The adjudication queue is recorded in the machine-readable report. There is deliberately no final primary acceptability estimate or general L4 quality-superiority claim.

## Costs and provenance

The first model was `gpt-4.1-mini-2025-04-14`, costing $0.07107040 across twenty provider calls. The second was `gpt-5.4-mini-2026-03-17`, costing $0.14744970 across twenty calls. Together with $0.04947433 generation/embedding cost, the total is $0.26799443 under a combined $0.50 ceiling. Usage was known for every request. Standard rates were checked in the official [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini) and [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini) documentation; costs are estimates, not account invoices.

Both judge manifests record model snapshots, prompt/harness/source hashes, request order, published pricing and limits. Their saved task/prompt/schema payloads were checked for equality across rounds, apart from model-specific settings. All grade records and raw responses, including the invalid ones, are retained under the two ignored runtime directories. No grade was inserted into the human-review template. No real email or message was sent.

See [supplementary_grading_v3.json](../reports/supplementary_grading_v3.json) for case-level scores and [development-comparison-v3.md](development-comparison-v3.md) for the actual investigation and verification outcomes. A teammate can independently review the anonymised packets, source bundle and blank grading template without access to these model judgments. The selected-verification review pairs are prepared but have not received separate content grades.
