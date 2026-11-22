# Two-minute market discovery demo

Use synthetic/public research text. Label any saved output as a **recorded benchmark**, not a live response. No message needs to be sent during the demo.

## 0:00-0:20 - one customer and one need

“Our proposed customer is a university innovation team helping forest-monitoring researchers find potential implementation partners. The researcher needs to understand inventory workflows and reference-measurement requirements before proposing a collaboration.”

The paying-customer and time-saving hypotheses remain unvalidated. We have not interviewed customers or measured preparation-time savings.

## 0:20-0:45 - describe the research

Paste the M02 development abstract from `data/market_benchmark/development_cases.json`, or use its saved benchmark source pool. Explain that academic retrieval is semantic, market retrieval is BM25, and a suggested market profile must have both an organisation description and a sourced email route.

The live portal retains its default two-role configuration and a six-per-kind maximum. The benchmark explicitly compared a single investigator and two specialists with a three-per-kind maximum. A live replay can differ stochastically and is not the identical scored configuration. The development-selected single configuration was not silently deployed after its poor final generalisation.

## 0:45-1:15 - review one supported match

Show Arbonaut if returned, or the clearly labelled recorded M02 single-investigator output. Open its details and source. Its precision-forestry/forest-asset description supports an initial conversation. Project co-participation is a consortium link; it does not prove a formal university agreement, data access or interest in the researcher's proposal.

Review the public email's role. A product/general routing address is not a verified project investigator. Ask for referral where appropriate. Reject weaker broad geospatial matches rather than treating every retrieved organisation as equally useful.

## 1:15-1:40 - prepare an introduction

Select the organisation and show the editable draft with a synthetic sender. Point out the connection between the research problem and one supported detail about the organisation, plus focused questions about inventory workflows and suitable colleagues. The researcher can edit the recipient and message. Sending remains a human decision. Do not open a mail client or send a real message during the course demo.

Saved email backup: in the portable results archive, `outputs/M02-single.json` contains the recorded draft. Inspect it with the restore command in `market-benchmark-results.md`; no API credit is needed to read it.

## 1:40-2:00 - show an actual failure and the benchmark

Show H07's saved result or the case-level report: a Germany-only request still received foreign companies under retrieval/specialists. The single investigator avoided that violation by returning no market shortlist, which still failed the task. This motivates deterministic constraint handling rather than another broad expansion.

Then show the final comparison: source-labelled task passes were 5/10 retrieval, 2/10 single and 5/10 specialists; strict joint passes were 4/10, 0/10 and 3/10. Specialists had the strongest typical-request ranking, but no approach met the 8/10 joint-pass target. No final output was replaced or used to tune the system.

The honest close is: “We have a working research-to-introduction prototype, a focused customer hypothesis and an evaluation that identifies the next risks to remove. It is not evidence of validated demand or production readiness.”


## Current verified workflow — 22 November 2026

Use the V3 app with `./run.sh --port 8766`. A final live browser check used this synthetic input (not a scored final case):

> We are developing a compact ultrasonic flow and temperature measurement package for monitoring heat-pump operation. We would like to discuss sensor integration constraints with a European manufacturer and find complementary university research on heat-pump instrumentation. We are seeking technical feedback; no pilot access or collaboration has been agreed.

It returned three academic matches and Allengra SRL as the one market introduction. The model-generated email preserved the sender's project, quoted the company source, copied its published email and stayed unapproved. No email client was opened. Future stochastic outputs can differ. This is a UI smoke check, not a substitute for the market benchmark or stakeholder feedback. See [V3 results](market-benchmark-v3-results.md) and `reports/market_workflow_browser_qa.json`.
