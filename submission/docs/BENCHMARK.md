# Evaluation overview

Start with [REVISION_RESULTS.md](REVISION_RESULTS.md): the latest paid four-request development rerun, including actual before/after RAGAS metrics, readiness, all negative factual-review grades and their consistency flags, costs, missing values and limitations. Requests and cached retrieval were reused; current model decisions and extractive emails are fresh. This is not an unseen test.

The earlier four-request results remain in `reports/calibrated_check.json` with their full original evidence archive in `data/calibrated_check`. The still earlier 8/10 strict versus 4/10 keyword baseline comparison remains in `reports/contribution_final.json` and `data/contribution_release`; that score belongs to its frozen historical version. No historical score is transferred to this version.

Run `python3 scripts/verify_submission.py` to verify the package inventory and reproduce saved metrics from raw records with network connections blocked. No new model execution, grading or API expense occurs during reproduction.
