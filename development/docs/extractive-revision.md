# Extractive outreach revision — paired development check

The writer now selects 1–3 original research sentences by index. Code rejects invalid, duplicated or reordered indices and inserts the original spans without paraphrasing. Template mode uses original research sentences too, rather than a potentially inferred planner summary. Recipient facts remain literal source quotations. Drafting requires a valid email with an associated published source; a missing binding returns an explicit contact-needed state. Human review and export gates remain unchanged.

The official central Newcastle engagement referral is retained with exact university/country identity and a referral-only scope. Northumbria is not mapped to Newcastle. No new capability descriptions, embeddings, sector coverage or retrieval ranking changes were introduced.

## Free check: fixed historical decisions, current code

`python3 scripts/evaluate_extractive_revision.py offline`

This replays the old selector/verifier replies through current publication rules and contact mappings, then creates new source-bound templates. It does not call models, acquire new retrieval, measure RAGAS or simulate a fresh decision. On the three applicable requests in each branch, all three selected matches have relevance-2 labels from the original source-only model labelling, published email routes and template drafts. The unsupported fourth request returns no recommendations. These are regression outcomes on known cases, not independent validation or a replacement for the previous benchmark. Source labels remain supplementary model judgements; the narrow packaging-company fit can still merit human review.

Details: `reports/extractive_revision_offline.json`. New template outputs are in `data/extractive_revision/offline_outputs/`. Historical reports/archives remain unchanged.

## Proposed paid paired rerun

Four original C01–C04 requests, cached retrieval and capability descriptions are fixed. Only the retained public contact metadata is refreshed (Newcastle), with an explicit delta. Previous pre-answer source-only labels are reused without positive-label filtering. Current selector/verifier and extractive model writer must produce fresh first outputs. The Mini factual reviewer and unchanged RAGAS 0.4.4 metric adapter then score recommendations and emails, separating academia and market. All errors, NA and missing values remain visible. No promise of higher scores or new historical 8/10 claim.

Protocol/code/input hashes: `data/extractive_revision/protocol.json`. New results will be saved separately as `reports/extractive_revision.json`, with retained provider records and an evidence archive. This is a consumed-case development comparison, not an unseen final test. Context precision is answer-conditioned and retrieval is unchanged.

Paid execution requires separate user approval of at most $0.60 additional budget; prior pilot-series known cost is $1.88408310. No paid rerun has been performed at preparation time. Never send email or commit automatically.

## Paid execution completed

The user separately authorised the additional $0.60 ceiling. The paid comparison completed all four cases and all 24 applicable RAGAS values for $0.45366408, with no budget stop. Results are mixed, including a lower market-email faithfulness score; see [extractive-revision-results.md](extractive-revision-results.md). No scores were corrected or hidden. All six email source/research/recipient bindings passed offline audit.
