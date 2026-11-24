# Duplicate-proposal recovery — offline candidate V3

The frozen V2 pilot recorded two failed executions because a selector returned the same known source ID more than once. These were valid source IDs, but the ranking contract expected one proposal per source. This fix is applied after the pilot; none of its answers or grades is replaced.

V3 retains the first ranked proposal for each known source and records later duplicate IDs/positions in the trace. The complete original selector output remains available. It does not merge conflicting proposal text, invent a source, accept a later answer because it looks better, or increase the verification-call bound.

Unknown proposal IDs still fail. Duplicate source records in the input still fail before API spending. Every retained proposal must pass the existing independent activity, input-compatibility, material-gap, source-index, literal-quote and optional-branch checks. A repeated source cannot rescue a rejected recommendation.

Offline regression replays the actual selector outputs that caused F01 and F03 to fail. Both now reach verification once per distinct source. The substitute verifier rejects every proposal, and both tests return no recommendation. This proves that duplicate formatting no longer crashes that stage and does not bypass rejection; it does not prove whole-workflow completion or scientific relevance.

Verification: 349 Python tests and 27 frontend checks passed. No new API calls, embeddings, model answers, grades or spending. Reproduce with `python3 -m unittest tests.test_contribution_matching`. Code and evidence references are pinned in `data/branch_evaluation/duplicate_recovery_manifest.json`.

The previous release remains the evaluated presentation reference. The V2 pilot still reports previous 4/4 versus candidate 2/4 completion. V3 is an offline-tested working-tree candidate with no new paid RAGAS/full-workflow score. The existing final submission ZIP is unchanged. No staging, commits or email sending.
