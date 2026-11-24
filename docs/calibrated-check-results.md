# Calibrated output: four new-request end-to-end check

Technical completion: **4/4**. Academia source/control behaviour: **3/4**; market: **3/4**.

Four assistant-authored, source-informed fictional requests were fixed with code/settings before acquisition: forest inventory (direct), environmental microfluidic handling (complementary), strict natural/polymer versus metal coating compatibility, and out-of-scope musicology investment. Known technology families and a deliberately unsupported case; not independent researcher questions or a population sample.

Actual planner/query embeddings and semantic academic/hybrid market searches ran for all requests. All pool labels were acquired with Strong before any recommendation. New selections, independent verification and editable drafts used actual app jobs. The conditional market expectation for the strict coating case was resolved from pre-answer source labels by a rule frozen before acquisition; its original request remains intact. No request or first answer was replaced, and no product tuning occurred during the check.

## Separate branch outcomes

| Case | Branch | Expected behaviour | Source/control pass | Public email/draft | Returned IDs |
|---|---|---|---|---|
| C01 | academic | shortlist | False | True | academic:101039795 |
| C01 | market | shortlist | False | False | none |
| C02 | academic | shortlist | True | False | academic:101343987 |
| C02 | market | shortlist | True | True | cordis:996643767:FR |
| C03 | academic | shortlist | True | True | academic:101334859 |
| C03 | market | shortlist | True | True | cordis:984044049:SE |
| C04 | academic | abstain | True | False | none |
| C04 | market | abstain | True | False | none |

| Branch | Requested shortlists | Supported plus published email/draft |
|---|---:|---:|
| academic | 3 | 1/3 |
| market | 3 | 2/3 |

Source/control behaviour includes appropriate abstention and is not recommendation accuracy. Readiness here requires source support and a sourced recipient/draft; it is not the historical full strict rubric or proof that an investigator can be reached. Source labels and factual reviews are supplementary model judgements, not human truth. No new 8/10 strict score is claimed.

## Supplementary email factual review

| Case | Status | Acceptable |
|---|---|
| C01 | reviewed | False |

Retained critical claim: I came across the project “Digital twins for understanding forest disturbances and recovery from space”. Its participation record lists Ghent University as coordinator. — Supported by provided project record; recipient is an institutional routing address, not a verified investigator.


Retained critical claim: The project objective states: "The key innovations will be: (1) the establishment of an unprecedented 4D dataset across 57 disturbed sites using terrestrial laser scanning (~11,500 individual trees); (2) the development of next generation methods to enable big data science of forest point clouds; ..." — Supported by provided source text, but it documents disturbance/digital-twin research rather than explicit tree-segmentation or inventory modelling expertise.


Retained critical claim: I am using a published organisational routing address, which may not reach the relevant project team directly. — Correctly flags recipient scope limits; no evidence that techtransfer@ugent.be is the project’s operative contact.

| C02 | reviewed | False |

Retained critical claim: We seek one European academic project with an explicitly documented microfluidic handling, flow-control or small-volume sensing method — Supported by the provided research brief and the cited Newcastle project description.


Retained critical claim: Membrane selectivity and bacterial-removal performance remain unproven. — This is a cautious research position, not a source-backed performance claim.


Retained critical claim: Your organisation’s published description states: "Fluigent was the first company to solve this problem by introducing an innovative technology: pressure pumps. Fluigent’s unique broad range of solutions for use in microfluidic and nanofluidics" — Matches the supplied company source text.

| C03 | reviewed | False |

Retained critical claim: It is based on multilayers of natural materials (food-waste derived proteins and natural oils) that are cross-linked (CL) with a single type of dynamic covalent bond, resulting in a modulation of the single layer property (intra-layer CL) as well as in adhesion control (inter-layer CL). — Supported by the project description; role attribution remains project-level, not a verified lab/facility claim.


Retained critical claim: Your organisation’s published description states: "The technology we use is our own patented OrganoClick technology for cellulose modification. Through this, various functional organic molecules can be “clicked on” to the cellulose fiber with strong chemical bonds." — Supports cellulose modification, but not explicit packaging-film processing or barrier-coating evidence for those substrates.


Retained critical claim: Could OrganoClick discuss whether its documented strong-bond cellulose modification and water-repellency treatment for paper/nonwovens could inform humidity resistance or adhesion in cellulose-based multilayer films? — Framed as a question; any compatibility or transfer relevance needs confirmation.

| C04 | no_drafts | NA |

## Actual RAGAS 0.4.4, Mini judge

| Branch | Metric | Mean | Scored / applicable | Errors or missing |
|---|---|---:|---:|
| academic | recommendation_faithfulness | 0.778 | 3/3 | 0 |
| academic | answer_relevancy | 0.295 | 3/3 | 0 |
| academic | context_precision_top3_eligible | 0.778 | 3/3 | 0 |
| academic | email_faithfulness | 0.695 | 2/2 | 0 |
| market | recommendation_faithfulness | 0.813 | 2/2 | 0 |
| market | answer_relevancy | 0.218 | 2/2 | 0 |
| market | context_precision_top3_eligible | 0.292 | 2/2 | 0 |
| market | email_faithfulness | 0.689 | 2/2 | 0 |

All returned recommendations are eligible, including inappropriate optional ones. No recommendation is NA for RAGAS, with missing required results retained as task failures. Recommendation and email grounding are separate; no averaging into accuracy. Context precision uses the actual first three eligible candidates, not selected-source filtering or relevance-based reordering. Full raw academic rankings and any date/participation exclusions remain in the pools. Faithfulness receives all retained branch assessment sources plus labelled user research context; email references include the bound source/contact and fixture sender.

## Interpretation and limits

This is a new-case check of the calibrated version, not a paired old/new comparison. Previous RAGAS scores used other requests: differences cannot establish that the calibration caused an improvement. The limited sample, source-informed authorship, deliberate rejection case and same-family model judgements prevent production or independent scientific-validation claims. Missing corpus coverage, contact suitability and real collaboration/market demand remain unverified. RAGAS may penalise questions, hypotheses and scope cautions; low scores are retained rather than treated as proven factual hallucination rates.

Estimated new cost **$0.548895**, within $0.69; combined with prior pilot/regression **$1.858563**, below the existing $2 cap. No document embeddings rebuilt, no model substitution, real email sending, email-client opening, staging or commits. Query and metric embedding calls are included. Standard token-rate estimate, not invoice.

Offline audit verified 106 request/usage records, all label-before-answer timestamps, four workflow checks and 19 metric values. Reproduce without API calls: `python3 scripts/report_calibrated_check.py`. Protocol/cases/raw evidence are in `data/calibrated_check/`; job bindings support timestamp reproduction without the app database. Every individual score/error is retained in `reports/calibrated_check.json`. The earlier evaluated submission ZIP is unchanged.


## Specific failures and reviewer uncertainty

C01 academia: the chosen forest point-cloud project was source-labelled 1. Two source-labelled-2 alternatives were already retrieved (Bretagne Sud rank3; Helsinki rank4). This is a selection/verification failure on available evidence, not proof of an embedding miss.

C01 market: Arbonaut ranked first and was source-labelled 2. Its verifier returned accept=true but input_compatible=false because explicit LiDAR/point-cloud methods were not documented, with material_gap=false and contribution_type=complementary. The code gate suppressed it. The request required documented operational forestry workflows from the company, not mandatory company LiDAR expertise. This exposes a possible mandatory-versus-optional constraint error. The frozen first outcome remains failed.

C02 academia: a source-supported Newcastle project was returned, but no retained email was available. The contact-needed result was honest; it still prevents a ready academic introduction. Re-embedding cannot supply a missing contact route.

The Mini email reviewer rejected C01/C02 while its prose acknowledged support; C01 also included an invented ellipsis inside a supposedly exact critical quotation. These require adjudication, not automatic treatment as demonstrated factual hallucinations. C03 additionally raises a substantive scope dispute: cellulose modification and water repellency for paper/nonwovens may not establish the requested packaging-film processing/barrier expertise. The pre-answer Strong source label remains 2. This disagreement is not silently resolved in favour of either model.

Next work should target branch-specific required/optional constraints, choosing the documented requested activity, and contact coverage/mapping. Do not buy embedding fine-tuning or a full RAGAS rerun on these results. For the clear C01 failures, model-labelled relevant sources were already retrieved.
