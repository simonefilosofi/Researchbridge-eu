# Development review and version 2 candidate

## Status and review method

The implementation assistant inspected the saved development outputs, selected traces and retained source bundle from `runtime/evaluation_development_v1/`. This is an internal diagnostic review after seeing architecture identities and costs. It is not independent grading, a blinded review or a new benchmark. No human rubric fields were filled, no old outputs were replaced, and no held-out cases were executed. No additional API calls were made for these changes.

Original results remain attached to commit `115d27fa65c13333155d9e69d9c9c96a7f653581`. The version 1 report and manifest remain historical records. The version 2 candidate described below has passed offline regression checks but has not run a fresh paid comparison.

## Source-based observations

| Development task | Observations on saved A0 and A1 outputs |
|---|---|
| D01: paediatric tumour segmentation | Both select DL-I-PBraTSC and cite its planned interpretable segmentation/classification work. This is a plausible topic match. The objectives describe a future clinician platform; proposed benchmarking must first establish delivery and access. A1's joint-step wording reads more like use of an available platform than the retained objective establishes. |
| D02: heated porous rock | Both select MaPSI, whose objective explicitly combines phase change, multiphase flow and fractured thermo-poroelastic media. This gives a concrete complementary modelling direction. Neither output proves that suitable software is available or can reproduce the user's lab setup. A0 explicitly lists access/observables as unknowns; both should make confirming prerequisites the first step. |
| D03: forest point clouds | Both select DeepForMaP. The full objective names self-supervised learning, zero-shot learning and geographically disjoint evaluation, supporting the methodological rationale. However, their attached sentence selections omit the main self-supervised/zero-shot and cross-domain statements. Correct quote identity does not establish adequate citation coverage. The objective describes classification/change detection, not necessarily the user's exact segmentation setup. |
| D04: heat-pump industry | A0 stops because of duplicate-message JSON concatenation, before research. A1 supplies a conditional service-diagnostics application and stakeholder questions. Its sector barriers and vendor service description support investigation, but do not establish that low-power sensing solves an unmet problem, reduces visits or has a buyer. |
| D05: forest industry | Both identify an existing inventory workflow and propose label-reduction interviews. A0 more explicitly questions whether fewer labels translate to less fieldwork. A1's proposed smaller field-supported annotation set remains a hypothesis: inventory reference measurements, training labels and independent validation data are different requirements. The sources do not prove the present labeling bottleneck or business saving. |
| D06: combined request | Both find Smart-Pumps, whose objective supports in-component sensing and monitoring. It does not establish low-power implementation or signal-processing details; these remain explicit unknowns. A0 never calls an industry tool. A1's industry role omits a discovered constraint note and returns insufficient evidence. Both miss the requested industry investigation outcome. |
| D07 and D08: missing research detail | Both ask for the task, modality or intended collaboration before recommending. This is appropriate clarification, rather than a failed recommendation. |
| D09 and D10: uncovered industry topics | Both return no industry application and disclose the coverage gap. That means the retained two-sector corpus cannot support an answer; it does not establish absence of a European market. |

Source identifiers: `project:101152004:objective`, `project:101002507:objective`, `project:101210701:objective`, `project:101147440:objective`, and the attached industry note IDs in each saved output. The full retained texts, source dates and URLs are in `source_review_bundle.json`. This review uses those retained texts rather than a live source refresh.

The selected verifier can add useful prerequisite questions, including access, compatibility and decision-maker checks. However, some saved comments ask for proof that a proposed future joint activity already appears in project documents. A proposal can be reasonable without that proof. Independent paired review should distinguish useful prerequisite warnings from merely labelling hypotheses unverified. The 17 unverified claims are not 17 factual errors. The verifier and citation-selection prompts are unchanged in this candidate, to keep the current intervention bounded.

## Version 2 intervention specified before its next paid run

Keep the evidence, models, generation settings, case requests, scoring rubric, routing contract and shared budgets unchanged. Apply this two-part maintenance bundle to both investigation configurations where relevant:

1. **Structured-output parsing:** retain assistant-message boundaries; accept byte-for-byte duplicate complete structured text without another provider call. Reject differing messages, invalid JSON, refusals and incomplete responses. Fragments within a single message remain supported. Do not select whichever conflicting output looks better.
2. **Evidence completion:** expose missing required industry evidence types and already discovered unread IDs to the industry planner and single-agent planner. Expose unsearched requested roles to the single agent. On premature finish, give at most one completion-feedback opportunity when the local call/tool budget has capacity. The agent still chooses the tool action and can decline irrelevant evidence; absent evidence still yields a gap. If that corrective read completes the requested evidence, proceed directly to final generation to conserve calls. Tool scopes, source-read authorization, output validation and global budget checks stay enforced.

This is a bundled variant, not an ablation. Any change in the next comparison cannot be assigned separately to the parser, planner state, prompt wording or completion feedback. It is not evidence of a general architecture advantage. Offline scripted regressions demonstrate the recovery path and limits; only fresh generation can test whether the model takes that path usefully.

## Versioning and verification

- Preserve `data/evaluation/evaluation_freeze_manifest.json` unchanged as version 1.
- Use `data/evaluation/evaluation_freeze_manifest_v2.json` as the active candidate freeze. It references the original manifest hash, reuses exactly its evidence/case/model assets and records current source hashes. It is preparation, not certification of a finished evaluation.
- The exact captured D04 response (`api_capture/D04-A0/002-response.json`) now parses to `search_industry` in an offline adapter check. The baseline failure remains a failure in the original results.
- All 164 tests pass, including duplicate/conflicting output handling, recovery from a skipped requested role, recovery of an unread adoption constraint, and bounded feedback with no invented opportunity.
- The old exact historical industry recordings intentionally fail request matching after the planner changes. The two unaffected historical cases still replay exactly. This is prompt drift, not permission to substitute a similar recording. Historical replay reports are not overwritten.
- Source/evidence fingerprint checks pass for version 2. The paid runner still reports `commit_required_before_paid_run` while this work is uncommitted. No execution gate is bypassed.

## Next comparison and human review

Give a teammate the original discovery packets, blank discovery grading template, retained source bundle and rubric described in [the first comparison](development-comparison-v1.md). Keep architecture mappings and these diagnostic notes hidden until their first-pass grades are saved. Nobody has been contacted automatically. Keep their independent grades separate from this assistant review.

After committing the candidate, run the same ten development requests for A0 and A1, plus the same predeclared selective verification policy, with one repetition and the existing $0.50 ceiling. Use a new output directory, for example `runtime/evaluation_development_v2/`; do not resume version 1 with changed code. Record every attempt, including new failures. Check regressions in clarification and unsupported sectors, as well as combined-request completion and cost. Compare quality only after source-based grading; do not relabel technical completion as accuracy.

The six final held-out cases remain reserved until development settings are chosen and frozen. Database expansion, more sectors, embedding changes and fine-tuning remain separate later experiments. They do not directly fix the observed parser and incomplete-investigation failures.


## Subsequent execution status

The candidate described above was committed and its fresh paid comparison is now complete; the earlier preparation and proposed experiment sections are retained as the pre-execution record. See [development-comparison-v2.md](development-comparison-v2.md) for the actual results, including the new A0 scope failure and two incomplete verifier reviews. No independent scores have been assigned.
