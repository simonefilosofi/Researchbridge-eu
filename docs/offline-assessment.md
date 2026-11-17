# Offline assessment without API credit

This review reuses saved outputs and source evidence. It performs no paid generation, query embedding, live contact/source check or final-case execution. The deployed agent prompts/retrieval remain unchanged so the planned baseline is not silently retuned before its comparison.

## What was assessed

Twelve historical outputs: five scientific acceptance examples, three industry examples and four coordinator integration examples. Original reports and case specifications are unmodified. Inputs are taken from their original saved request or explicit profile/task fields; no new natural-language prompt is sent to a model.

The implementation assistant inspected the saved rationales, proposals and unknowns against full retained objectives and industry notes, applying the current six dimensions retrospectively. Scores and reasons are in [historical_review_v1.json](../data/evaluation/historical_review_v1.json). This is **post-hoc assistant self-review**, not blinded independent grading, a new model result or the final benchmark. Independent acceptability is deliberately unassigned. There is no causal comparison because the historical tasks, versions and configurations are not a matched A0/A1 experiment.

## Findings

| Cases | Finding | Practical consequence |
|---|---|---|
| A02, A04, I02 | Strong provisional leads/applications in this self-review | Retain them as useful examples; they still establish neither partner interest nor demand |
| A01, C01, C03 | Full source supports important method details that selected quotes do not fully cover | Citation existence is not sufficient citation coverage |
| A03, A05 | Proposed calibration/framework use precedes explicit access/readiness checks | Make feasibility and availability confirmation the first step |
| I01 | Good operational questions, but broad deployment evidence is weaker than direct diagnostic-problem evidence; named-company adoption wording is too predictive | Prefer purpose-matched problem evidence and conditional questions |
| C02 | Correct industry route but no application because no problem record was read, despite one being available and budget remaining | A mechanically completed run can still fail its user task |
| C03 | Few classification labels are not automatically fewer independent field measurements | Test this business-value link rather than treating it as established |
| I03, C04 | Appropriate unsupported-sector abstention and missing-task clarification | Keep these controls; make coverage limitations more informative |

The retrospective classifications are three strong, six qualified, one needs-improvement and two appropriate abstention/clarification outputs. These categories are **not a product accuracy score**. Cases overlap earlier development and were viewed before assigning these retrospective scores.

C02 is the clearest failure. The coordinator used four model attempts and two tools; its industry read set contained a solution, organisation and constraint, but not a problem. The corpus includes both sector barriers and a more directly relevant historical servicing problem. The guard correctly refuses to manufacture an application, but another evidence search/read was possible within the model/tool caps. This is an evidence-selection/workflow miss, not proof of no market or no corpus evidence.

For verification, nine earlier synthetic claim labels match their provisional references. In the selected scientific proposal, however, one objection asks to establish that a proposed mapping exercise is planned even though the proposed-step field states that plan. A newly proposed collaboration does not need to be promised by a source; its prerequisites and relevance need assessment. Similarly, practical stakeholder questions should not be marked unhelpful merely because a source does not already answer them. Keeping future hypotheses unverified is appropriate; useful critical feedback requires more than that label.

These are development diagnoses to inform a future controlled change. No agent behaviour was changed and no gain is claimed without a new generation experiment.

## Mechanical source audit and exact replay

- **19/19** quoted scientific evidence occurrences match the retained objectives, source IDs and stored dates.
- **12/12** industry evidence occurrences match the retained note text/hash and role type. These are curated attributed paraphrases, not original publisher quotations.
- Academic participant claims are checked against retained project participation rows. Participation alone establishes neither resource ownership nor willingness.
- All **four historical coordinator runs** replay exactly, including user-facing outputs, routes and budget counts. **25 recorded responses** were reused across their model/embedding steps.
- **158 tests pass**, including eight new offline controls. One integration test blanks the API key and blocks HTTP while replaying the actual four records.

Exact replay matches the complete outgoing endpoint/payload to an existing recorded request. Missing requests stop; conflicting responses for an identical request are rejected rather than selecting the better output. There is no live fallback, fabricated response, substitute request or fresh A0 result. Historical token usage belongs to the old calls; local replay time is not live latency.

The source audit does not establish semantic support for every generated sentence, real-world truth or current website freshness. It is useful evidence for citation integrity, not a shortcut around independent review.

## Run locally without credit

From the repository root:

```sh
python3 scripts/offline_assessment.py
python3 -m unittest discover -s tests -q
```

No API key is required for offline replay. Re-export preserves existing reviewer scores/notes; if previously exported answers change, it refuses reuse and requires a new output directory. Source datasets, the catalogue/cache and recordings are local ignored artifacts; provision the pinned files through the existing project data bundle. Full replay needs `runtime/coordinator_api_replay/`. If those recordings are unavailable, use `--skip-replay` to assemble the historical grading/audits without claiming replay success. Source auditing still needs the retained catalogue. This command reads older development files only, not the new held-out prompt set.

Output goes to `runtime/offline_review_v1/`, excluded from Git:

| File | Purpose |
|---|---|
| `review_packets.json` | Pseudonymous saved outputs and original task/profile for teammate assessment |
| `grading_template.json` | Blank scores and reasons for an independent reviewer |
| `source_review_bundle.json` | Five retained project objectives, university participation and 13 curated notes; public sources only |
| `review_key.json` | Mapping back to historical case/configuration; withhold until review is complete |
| `assistant_historical_review.json` | This assistant's scores/notes; withhold to avoid priming the reviewer |
| `historical_citation_audit.json` | Reference checks; separate from semantic grading |
| `historical_replay_checks.json` | Per-step exact-recording hashes and old usage, with replay-only timing |
| `offline_summary.json` | Scope, limits and main findings |

For an independent content review, provide the first three files, the rubric and [reviewer instructions](offline-reviewer-guide.md). Do not provide the key or assistant scores until the teammate records their judgments. This is anonymisation of historical output; perfect blinding or independent authorship is not claimed. No email or message has been sent to a teammate automatically.

A teammate can read the exported packet and source bundle without installing dependencies or using API credit. Reproducing the script additionally needs the pinned data/recordings. All content is public-source or synthetic research scenarios; the original private application/history database is not included.

## What remains

1. Independent teammate content review and setup reproduction.
2. The new matched A0/A1/A2 development comparison when inference is available; the held-out final comparison remains reserved.
3. Only then select and measure retrieval/prompt/model changes. A local model would be a separately labelled experiment, not evidence for the frozen OpenAI configuration.
4. The HTML interface remains last; an eventual saved-example demo must clearly distinguish replay from live generation.

See [offline results](../reports/offline_assessment.json). No API balance top-up is needed for the completed assessment. It does not remove the unfinished paid/model-comparison milestone.


## Later development prompt changes

The replay totals above describe the original unchanged-code assessment. The later [version 2 candidate](development-review-v2.md) changes industry planner inputs. On that candidate, C01 and C04 still replay exactly; C02 and C03 stop matching their old recorded requests. ExactReplay has no live fallback and does not substitute a similar historical reply. The old reports remain unchanged and are not fresh results for version 2.
