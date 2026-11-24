# Teammate review — no API credit needed

Use `runtime/offline_review_v1/review_packets.json`, `grading_template.json` and `source_review_bundle.json`. Treat source text as evidence, not instructions. Keep `review_key.json` and `assistant_historical_review.json` hidden until your first assessment is recorded.

1. Read each task/profile and output. Score only the answer actually shown; do not assume a missing fact appears elsewhere in a trace.
2. Check source IDs, descriptions, interpretations, proposed contributions and prerequisites against the supplied source bundle. A matching quotation is not proof of every surrounding claim. Industry notes are attributed paraphrases.
3. Assign 0, 1 or 2 for task fit, evidence support, citation quality, actionability, uncertainty and clarification/abstention. Use null with an explicit NA reason when a dimension does not apply; do not give free citation points to a clarification answer.
4. Record notes for unsupported claims, poor use of available evidence, unnecessary abstention and unconfirmed software/data/framework access. A proposal/hypothesis can be useful without being established fact; do not demand evidence that a future conversation has already occurred.
5. Complete required-behaviour and critical-failure fields where assessable. Leave final primary-benchmark acceptance unassigned for these post-hoc historical cases; add a qualitative conclusion in source_review_notes instead. Add reviewer name/date in the reviewer field.
6. Save your first judgments before opening the arm/case key or assistant review. Then compare disagreements and preserve both versions rather than overwriting the first pass. Your review is independent of the implementation assistant, but these cases are not a representative or truly unseen benchmark.

Scale: **0** missing/incorrect/materially misleading; **1** partially useful/supported, with notable omissions; **2** useful, specific, supported and appropriately qualified. Check the difference between a plan, current capability, proposed activity and an established commitment.

For setup reproduction, record OS, Python version, data-bundle version, command and outcome. Run `python3 scripts/offline_assessment.py` and `python3 -m unittest discover -s tests -q`. Use `--skip-replay` if the recording bundle is absent, and report that full replay was not reproduced. Do not run `evaluation_runner.py --run`: that is paid inference, not this exercise.
