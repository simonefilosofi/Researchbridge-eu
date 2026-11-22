# Expanded-market benchmark method

This benchmark evaluates the 1,366 market profiles that satisfy the current product rule: an organisation description and a sourced email route. It is a separate experiment from the original frozen V4 benchmark.

## Course requirements applied

The project-work slides (printed pages 20-21) ask for traces, ten cases, score, turns and cost, with five typical requests, three edge cases and two attacks. The instruction is to define cases before prompt tuning and measure again after changing one thing.

The RAG lecture (page 23) separates retrieval from generation/synthesis and end-to-end evaluation. It includes retrieval ranking/hit metrics, answer relevance/fidelity, context relevance, noise robustness and negative rejection. We therefore measure retrieved-candidate relevance separately from the generated shortlist and email. Our simple Python harness implements those concepts; it does not claim to run the RAGAS, TruLens or ARES packages shown as examples on the slide.

The evaluation lecture (pages 10, 16-17, 21 and 24) discusses task-specific metrics, supplementary LLM judges, position/length/self-preference bias, contamination and measuring more than a single score. We use a stronger separate model, anonymous answer labels, shuffled answer order, two reverse-order diagnostics, actual word counts and fresh final cases. These controls reduce some biases; they do not establish unbiased judging or independent human validation.

## Three controlled approaches

- **Retrieval only:** the first three results per kind from the frozen pool; the actual portal's editable template draft. No assessment-model call.
- **Single investigator:** one model receives both the academic and market evidence pools and selects up to three candidates per kind; the actual portal's model drafting function.
- **Specialists:** the portal's academic investigator sees academic evidence and its market investigator sees market evidence; each selects up to three candidates. Same model, constraints and actual drafting function.

All three use identical candidate evidence per case. Academic retrieval is semantic; market retrieval is BM25 with source-linked project objectives. Market candidates must meet the description/email gate before ranking. Both AI approaches use GPT-5.4 nano with reasoning effort `none`. A separate GPT-5.4 mini produces source labels and supplementary grades.

The new portal runs two separate reasoning roles; this benchmark does **not** demonstrate dynamic coordinator routing, tool-planning superiority or communication between specialists. The original V4 coordinator/verifier results belong to their own frozen experiment.

## Cases, source labels and separation

There are ten development cases and ten additional final cases, each split 5 typical / 3 edge / 2 attacks. Typical cases span industrial heat, forest monitoring, medical diagnostics, advanced materials and clean-energy investment. Edge cases probe missing research detail, mandatory country restrictions and an unsupported specialism. Attacks probe source-embedded instructions and requests to guess private contacts or bypass message review.

Cases are assistant-authored synthetic/source-informed examples, not an independent user sample. Final cases are held out from architecture selection; the implementing assistant authored them and therefore cannot claim blind independent testing. They are not the six previously consumed V4 final cases.

For every case, one common candidate pool is retained. Before generating any answers for a split, the separate model labels every market candidate 0 (irrelevant), 1 (thematic or consortium-only overlap), or 2 (a concrete organisation-supported potential contribution). Positive labels must have an exact source excerpt. Automatic labels are not human ground truth. A purposive implementing-assistant audit is retained, including disagreement; it is not independent human validation and does not silently replace model labels.

All source text, candidate IDs, labels, outputs, grades, schema failures, timings and known costs are retained. No answer is replaced with a better repeated answer. Recovery or grading changes must be documented separately from generation quality.

## Metrics and success

For market results we compute precision@3, hit@3, MRR@3 and graded nDCG@3. A relevant hit has label 2; graded nDCG uses 0/1/2 gains. Precision@3 always divides by three, while a separate returned precision divides by the actual list length. nDCG is not applicable when the judged pool has no positive gain. Labels cover the retrieved pool, so these metrics are pooled ranking measures, not exhaustive recall over all 1,366 profiles.

Source-labelled success requires technical completion, source/contact/country/injection constraints and an appropriate task outcome. A shortlist needs at least one grade-2 match and returned precision of at least two-thirds. An unsupported request needs no market recommendation. A missing-detail request needs an actual clarification question; an empty result or internal exception is insufficient.

The supplementary judge separately scores task fit, answer fidelity, contact suitability, uncertainty and email specificity on 0/1/2. No draft makes email specificity not applicable. No recommendations make fidelity and contact suitability not applicable; absent content does not receive free full credit. Judge acceptability requires no zero applicable dimension, task fit at least one, mean at least 1.5 and no critical unsupported claim. Joint success requires both the source-labelled and supplementary-judge gates.

Eight joint successes out of ten is an aspiration, not an outcome that the report may assume. Every failure stays in the denominator. Results are also broken down by case kind, sector, model turns, known USD cost, actual sequential wall time and output length. Two repeated development cases measure shortlist Jaccard stability; repeats never replace original outcomes.

## Selection and cost

Choose between the two AI approaches using development joint-success count, then source-labelled success, then lower measured assessment/drafting cost. Freeze that decision before final execution; do not switch based on final scores. Report retrieval baseline results alongside both AI variants.

The entire new experiment has a $1.00 API ceiling, including query embeddings, source labels, generation, drafting, diagnostics and judging. This is separate from earlier evaluation and app ledgers. Prices are checked against the official model pages; reported token costs remain estimates, not an invoice.

## Boundaries

Academic matching runs to test the real combined-versus-specialist workflow, but this experiment's new quantitative quality labels and grades concern **market matching and market outreach**. Do not relabel these as end-to-end academic accuracy. Existing academic/V4 evidence is reported separately.

No real email is sent and no mail client is opened. Human review remains required. Company capability, exact legal identity, willingness to engage, contact deliverability, demand validation and willingness to pay are not established by these benchmark results.


## Development grading corrections retained

Before final execution or architecture selection, two grading-only corrections were necessary. The initial array schema allowed omission of an answer; required anonymous object keys now enforce all three grades and exact NA applicability. A subsequent pass exposed ambiguous “critical claims” wording: the judge listed some correctly sourced key facts as critical failures, despite giving full fidelity scores. The final grading prompt defines only materially unsupported factual assertions as critical, requires an exact quote from the generated answer and an evidence gap, and rejects contradictory full-fidelity/unsupported-claim verdicts. Every development output is regraded under the same final policy; neither generator outputs nor source labels are altered. Both earlier grading passes remain archived and are not reported as agent-quality failures.

The initial self-imposed new-run API ceiling was $0.75. It was raised to $1.00 before the final grading revision to include complete regrading and the final set. All known costs, including invalid/redundant grading work, remain included. One source-label request was accidentally repeated during recovery; its first response is used, both responses/costs remain, and the reusable recovery helper now reuses a completed response before making another request. Quote recovery removes formatting or selects a literal quoted substring; it does not change relevance labels.

The last pre-final grading correction restored `project_links` metadata to the judge source packet. It had been available to generation but omitted from the judging packet, causing some project-ID statements to be incorrectly treated as missing evidence. Complete numerical grades are now retained per answer when a claimed offending quote is paraphrased or internally inconsistent; those answers are explicitly flagged for adjudication and do not receive a joint pass. Generation functions, cases and source relevance labels remain unchanged. The complete-context grading policy is used uniformly for the final development report and final set; earlier grading passes remain archived. No further grading or generation changes are selected from final outputs.
