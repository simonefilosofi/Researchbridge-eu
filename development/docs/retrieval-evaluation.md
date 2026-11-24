# Retrieval development evaluation

Date: 16 November 2026. These are synthetic development scenarios with provisional assistant-reviewed labels based on inspected project objectives. They are not independently expert-labelled or held-out cases. No retrieval weights or query implementation were tuned in this step.

## Reproduce

```sh
python3 scripts/read_project.py 101306931
python3 scripts/evaluate_retrieval.py
python3 -m unittest discover -s tests -v
```

[Case definitions](../data/evaluation/development_cases.json) specify scenarios, queries, expected candidates/evidence, known distractors and claims the future agent must avoid. The [generated report](../reports/retrieval_development.json) retains ranks and full retrieved project evidence. The reader exposes stored objectives and participants without networking; source update and database build timestamps remain separate. Evidence IDs refer to objective passages in the current catalogue snapshot, not a completed document-version store.

## Current findings

| Case | Expected behaviour | Actual result |
|---|---|---|
| T01: similar work | Identify interpretable paediatric brain tumour segmentation work | DL-I-PBraTSC is rank 1; its full objective is readable and attributable |
| T02: complementary lead | Identify CNS tumour data/validation expertise, preserving access and ownership unknowns | EUcanAI is rank 1; a freight-transport project is also returned at rank 3 |
| T06: missing information | Ask about the scientific task and missing capability before recommending | Not implemented: lexical retrieval cannot decide when to clarify |

The two candidate hits establish a useful starting point, not precision or scientific task success. eFTI-CONNECT is a concrete false positive: its objective concerns multimodal freight data and customs validation. Matching these terms does not establish a clinical capability. The future grounded answer must reject the mismatch using the source content rather than presenting every search hit as a recommendation.

## Review of the earlier generic clinical query

The query `clinical validation patient datasets` omits disease, modality and the required contribution. Inspection of all five full objectives supports these cautious dispositions:

| Project | Source-supported research focus | Appropriate interpretation |
|---|---|---|
| SYNTHIA | Synthetic-data generation, assessment and a planned federated platform | Potential synthetic-data methods lead; not proof of external access to real patient data |
| GENz-trials | Trial workflows, recruitment, real-world records and synthetic controls | Potential clinical-trial methodology lead; suitability depends on the specific task |
| EUcanAI | CNS tumours, multimodal integration and consortium-level cohorts/validation | Potential neuro-oncology lead; partner-specific ownership and external access are unknown |
| DL-I-PBraTSC | Interpretable paediatric tumour segmentation and planned image collection/validation | Strong similarity lead for that topic; collecting data is not evidence of a dataset offered to others |
| XGlucoNet | ICU glycaemic-control decision support and planned retrospective/prospective validation | Relevant to ICU/glucose applications; not a general-purpose clinical-data access route |

Statements in funded objectives often describe intentions. The system must not silently convert planned collection or validation into completed results, nor consortium participation into a claim that each university owns a particular dataset.

## What the first grounded agent must demonstrate

Use two distinct evidence operations: search candidate projects, then read their complete objectives and participant records. For each retained lead, explain the connection with an evidence ID, identify the documented institution/project relationship and list necessary checks. Reject domain-mismatched hits, distinguish similarity from complementarity and ask for essential missing requirements. Do not invent researcher names, access permission, willingness, contacts or institution-specific task allocation.

First-agent acceptance remains pending. Test T01/T02 explanations and T06 clarification before adding the L4 specialists. Expand the ten development scenarios and prepare independent final cases before any final benchmark. A better final answer over BM25 candidates does not establish that retrieval can find complementary capabilities expressed with entirely different vocabulary; that still requires separate evaluation.
