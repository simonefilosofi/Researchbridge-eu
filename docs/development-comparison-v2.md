# Second paid development comparison

## Execution and scope

Version 2 ran at committed revision `b9f31405ef3adcc5118d1f86130af2ecd357d7b2`, using the same frozen evidence assets, model snapshots, requests, rubric, limits and seeded execution order as version 1. This is one development repetition per version, not final held-out evaluation. No prompt, source or code changes were made during execution, and failed outputs were not rerun. The candidate bundles structured-message parsing, planner evidence-progress state, prompt wording and bounded completion feedback; it is not an ablation of those changes.

The run collected 20 investigations, six applicable paired verifier reviews and four not-applicable accounting records. Actual provider responses were captured through the same curl transport bridge used for version 1. Instrumented budget timing includes physical HTTP duration and local replay processing, excluding orchestration waiting; it is not uninterrupted application latency and cannot establish a service speed ranking.

There were **117 physical provider requests** (98 generation, 19 query embeddings), with **$0.05625899 estimated total token cost**, zero unknown usage and a $0.50 ceiling. All paid request records are completed, including responses whose model output failed application validation. No real outreach, shared paid draft samples or held-out cases ran. Temporary authorization configuration was deleted and is not part of the artifacts.

## Investigation comparison

| Measure | Single agent v1 | Single agent v2 | L4 v1 | L4 v2 |
|---|---:|---:|---:|---:|
| Technical completion | 9/10 | 9/10 | 10/10 | 10/10 |
| Requested sections or expected clarification/gap | 8/10 | 9/10 | 9/10 | 10/10 |
| Covered cases with all requested sections | 4/6 | 5/6 | 5/6 | 6/6 |
| Expected clarification/unsupported outcomes | 4/4 | 4/4 | 4/4 | 4/4 |
| Model calls | 38 | 44 | 39 | 40 |
| Query embeddings | 10 | 12 | 7 | 7 |
| Investigation cost | $0.02019305 | $0.02738255 | $0.01680753 | $0.01759564 |

These are structural outcomes and execution counts, **not independent factuality or usefulness scores**. In particular, ten structured outcomes do not establish ten good collaboration recommendations: four cases appropriately ask for clarification or report corpus gaps. Source-informed development witnesses and a tiny sample limit generalisation.

Both configurations now return academic and industry sections for D06, the combined request they missed in version 1. A0 reads the previously omitted adoption-constraint note; A1 also reads all three required industry evidence types. Their proposed service-diagnostics applications retain unknown benefit, access and buyer interest, along with questions about existing workflow and integration. Neither output validates market demand.

No completion-feedback branch was invoked anywhere in this run. Thus this experiment does not show that the bounded corrective branch caused recovery; changed planner instructions/state, ordinary stochastic variation, or their combination may explain it. The branch has scripted offline regression coverage only. The current stack did not hit the old duplicate-message parsing failure; its handling remains established by offline testing of the exact original response, not by claiming that duplicate provider messages recurred during this run.

### New single-agent failure

D01 is an academic-only paediatric tumour request. The single agent located and read DL-I-PBraTSC, then also read STRATUM and continued searching. It eventually attempted `search_industry` even though its intake route was scientific. The scope guard rejected this action before the industry tool ran; the result is retained as incomplete, with no published recommendation. The correct lead was retrieved, so this is a planning/scope-selection failure rather than proof of missing data or poor embedding recall. It used seven model calls, five academic tools and three query embeddings before stopping.

V2 therefore recovers the old D04 and D06 structural misses but loses D01 for the single agent. Its technical completion stays 9/10 and its cost increases. The L4 investigators complete all ten cases in this sample. These observations justify further development checks, not a general causal claim that multiple agents always outperform one agent.

## Verification regression

| Measure | v1 | v2 |
|---|---:|---:|
| Applicable reviews | 6 | 6 |
| Reviews completed | 6 | 4 |
| Additional cost | $0.01091470 | $0.01128080 |

D04 and D05 verification returned `supported` for future/application hypotheses, which the retained contract forbids. Each used its one correction opportunity and still failed validation. Their status remains incomplete, with no certified review. Do not omit these cases, score their missing checks as factual accuracy, or treat paid HTTP completion as successful verification. The original investigation proposals are unchanged; no outreach authorization is granted.

The four completed reviews contain four supported mixed claims and eight unverified hypotheses. Those counts exclude the two incomplete reviews and are not verifier accuracy. The L4 investigation cost plus this attempted verification stage totals $0.02887644; only four selected reviews completed. A strong discovery result does not establish reliable end-to-end verification.

## Evidence checks and review artifacts

All 16 attached scientific quote occurrences match retained source text/IDs/dates. All 19 industry-note occurrences match retained notes and evidence roles. These are mechanical evidence-link checks, not proof that every generated claim is supported or the recommendation useful.

Tracked machine-readable results: [development_comparison_v2.json](../reports/development_comparison_v2.json). Version 1 results and the original freeze remain unchanged. Version 2 source/evidence hashes match its execution manifest.

Full ignored artifacts are in `runtime/evaluation_development_v2/`: execution/config manifests; thirty case/arm accounting records; exact API payloads, responses and transport timings; provider ledger; capture harness and analysis summary; source bundle and citation audit; anonymised discovery packets and blank grading templates; six paired verification examples and a separate identity key. Missing verifier checks remain visible in the paired examples.

Use the original rubric for independent source-based grading. Keep costs, identity mappings and this diagnostic analysis away from the reviewer until first-pass judgments are saved. No independent reviewer has yet assigned scores; assistant diagnostic review is not a substitute. Both versions should be graded before choosing quality-based winners.

## Next development decision

Keep this run immutable. The two narrow next candidates are (1) restrict the single-agent planner's allowed action enum to the requested roles while retaining runtime authorization, and (2) constrain verifier status per claim kind so a hypothesis cannot generate `supported`, while still separating source facts from proposed activities. These would be a new version, with new hashes and a new output directory; do not edit this run into a success. Do not spend on repeated failed cases to seek a better answer.

First collect independent quality judgments where possible. Resolve discovery scope and verifier contract reliability before broad data expansion, new sectors or embedding fine-tuning. The six held-out cases remain unexecuted and reserved for the final frozen configuration. The 164-test offline suite still passes; that does not erase these live-model failures.
