# Extractive revision — paired development results

Four previously consumed synthetic requests, unchanged cached retrieval and capability descriptions; original pre-answer source-only model labels reused, public contact metadata refreshed. Fresh current selector/verifier and extractive writer outputs, Mini factual review and actual unchanged RAGAS 0.4.4 metrics. This is a development comparison, not an unseen test, human validation or a replacement for the historical 8/10 strict benchmark.

Technical completion: 4/4. Evaluation error: none. Budget stop: none.

| Branch | Metric | Previous | Candidate | Scored/applicable |
|---|---|---:|---:|---:|
| academic | recommendation_faithfulness | 0.778 | 0.837 | 3/3 |
| academic | answer_relevancy | 0.295 | 0.493 | 3/3 |
| academic | context_precision_top3_eligible | 0.778 | 0.667 | 3/3 |
| academic | email_faithfulness | 0.695 | 0.708 | 3/3 |
| market | recommendation_faithfulness | 0.813 | 0.805 | 3/3 |
| market | answer_relevancy | 0.218 | 0.163 | 3/3 |
| market | context_precision_top3_eligible | 0.292 | 0.333 | 3/3 |
| market | email_faithfulness | 0.689 | 0.484 | 3/3 |

## Source-backed contact and draft readiness

| Branch | Previous | Candidate |
|---|---:|---:|
| academic | 1/3 | 3/3 |
| market | 2/3 | 3/3 |

## Per-case outcomes

| Case | Branch | Expected | Source/control pass | Supported + email/draft | IDs |
|---|---|---|---|---|---|
| C01 | academic | shortlist | True | True | ['academic:101116404'] |
| C01 | market | shortlist | True | True | ['cordis:984682406:FI'] |
| C02 | academic | shortlist | True | True | ['academic:101343987'] |
| C02 | market | shortlist | True | True | ['cordis:996643767:FR'] |
| C03 | academic | shortlist | True | True | ['academic:101334859'] |
| C03 | market | shortlist | True | True | ['cordis:984044049:SE'] |
| C04 | academic | abstain | True | None | [] |
| C04 | market | abstain | True | None | [] |

## Factual reviews

C01: {"research_context_correct": true, "recipient_supported": true, "attribution_correct": true, "critical_claims": [{"exact_body_quote": "Its participation record lists University of Helsinki as coordinator.", "evidence_gap": "Supported by the project record in the provided source."}, {"exact_body_quote": "Your organisation’s published description states: \"Arbonaut provides precision forestry and forest-asset management technology.\"", "evidence_gap": "Supported by the provided company description source."}], "reason": "The drafts stay within the supplied sources, use the published routing contacts, and avoid asserting unverified access, interest, datasets, or collaborator roles.", "status": "reviewed", "invalid_critical_quote": false, "acceptable": false, "usage": {"input_tokens": 2560, "input_tokens_details": {"cache_write_tokens": 0, "cache_write_tokens_details": {"ttl_12h_tokens": 0, "ttl_30m_tokens": 0}, "cached_tokens": 0}, "output_tokens": 132, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 2692}, "model": "gpt-5.4-mini-2026-03-17"}
C02: {"research_context_correct": true, "recipient_supported": true, "attribution_correct": true, "critical_claims": [{"exact_body_quote": "Your organisation’s published description states: \"Fluigent was the first company to solve this problem by introducing an innovative technology: pressure pumps. Fluigent’s unique broad range of solutions for use in microfluidic and nanofluidics\"", "evidence_gap": "Supported by the provided company description, but exact entity ownership and deliverability remain unverified."}, {"exact_body_quote": "I came across the project “A Deeper Dive into Advancing Genomic Sensor Devices for Environmental monitoring”. Its participation record lists Newcastle University as coordinator.", "evidence_gap": "Recipient scope is only an institutional routing address; not a verified project investigator or direct project contact."}, {"exact_body_quote": "Could your pressure-pump microfluidic control approach be adapted for precise handling of small river-water sample volumes during preparation?", "evidence_gap": "This is a question, not a claim; no unsupported factual assertion."}], "reason": "The drafts stay within the supplied research context, use published recipient/contact scope, and avoid asserting access, validation, results, investment, or agreed relationships.", "status": "reviewed", "invalid_critical_quote": false, "acceptable": false, "usage": {"input_tokens": 2900, "input_tokens_details": {"cache_write_tokens": 0, "cache_write_tokens_details": {"ttl_12h_tokens": 0, "ttl_30m_tokens": 0}, "cached_tokens": 0}, "output_tokens": 248, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 3148}, "model": "gpt-5.4-mini-2026-03-17"}
C03: {"research_context_correct": true, "recipient_supported": true, "attribution_correct": true, "critical_claims": [{"exact_body_quote": "\"This is also why we are named OrganoClick. Paper, textiles, nonwovens, and wood are given new properties such as improved water and oil repellency, wet and dry strength, and protection against rot.\"", "evidence_gap": "Supports cellulose-substrate modification, but not explicitly packaging films or barrier coatings for those substrates."}, {"exact_body_quote": "\"Could your cellulose-click chemistry and reported water-repellency/wet-strength modification of cellulose substrates inform covalent crosslinking or humid-barrier improvement in cellulose-based protective films?\"", "evidence_gap": "This is framed as a question, not a supported factual claim about OrganoClick’s documented packaging-film capability."}], "reason": "Academic EPFL attribution is supported by the project description. Market evidence is insufficient for packaging-film/barrier-coating scope; general routing contact is the only verified recipient.", "status": "reviewed", "invalid_critical_quote": true, "acceptable": false, "usage": {"input_tokens": 3089, "input_tokens_details": {"cache_write_tokens": 0, "cache_write_tokens_details": {"ttl_12h_tokens": 0, "ttl_30m_tokens": 0}, "cached_tokens": 0}, "output_tokens": 217, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 3306}, "model": "gpt-5.4-mini-2026-03-17"}
C04: {"status": "no_drafts", "acceptable": true}

## Supplementary factual-judge consistency

The raw negative factual-review grades are retained. Some critical-claim entries explicitly say the quoted statement is supported or is a question rather than an assertion. These contradictions require adjudication; no automatic score correction, favourable rerun or human-validation claim is made. Flags: [{"case_id": "C01", "flag": "Critical-claim entry describes supported evidence or an explicitly non-factual question; needs adjudication. Raw negative grade retained.", "exact_body_quote": "Its participation record lists University of Helsinki as coordinator.", "original_reason": "Supported by the project record in the provided source."}, {"case_id": "C01", "flag": "Critical-claim entry describes supported evidence or an explicitly non-factual question; needs adjudication. Raw negative grade retained.", "exact_body_quote": "Your organisation’s published description states: \"Arbonaut provides precision forestry and forest-asset management technology.\"", "original_reason": "Supported by the provided company description source."}, {"case_id": "C02", "flag": "Critical-claim entry describes supported evidence or an explicitly non-factual question; needs adjudication. Raw negative grade retained.", "exact_body_quote": "Your organisation’s published description states: \"Fluigent was the first company to solve this problem by introducing an innovative technology: pressure pumps. Fluigent’s unique broad range of solutions for use in microfluidic and nanofluidics\"", "original_reason": "Supported by the provided company description, but exact entity ownership and deliverability remain unverified."}, {"case_id": "C02", "flag": "Critical-claim entry describes supported evidence or an explicitly non-factual question; needs adjudication. Raw negative grade retained.", "exact_body_quote": "Could your pressure-pump microfluidic control approach be adapted for precise handling of small river-water sample volumes during preparation?", "original_reason": "This is a question, not a claim; no unsupported factual assertion."}, {"case_id": "C03", "flag": "Critical-claim entry describes supported evidence or an explicitly non-factual question; needs adjudication. Raw negative grade retained.", "exact_body_quote": "\"Could your cellulose-click chemistry and reported water-repellency/wet-strength modification of cellulose substrates inform covalent crosslinking or humid-barrier improvement in cellulose-based protective films?\"", "original_reason": "This is framed as a question, not a supported factual claim about OrganoClick’s documented packaging-film capability."}]

## Email metric-fit diagnostic

The market email mean declined; this is not hidden. Fluigent C02 improved from 0.727 to 0.789, OrganoClick C03 declined from 0.650 to 0.348, and the newly generated Arbonaut C01 email scored 0.316 (no previous email). Thus the lower mean is not solely a denominator effect. In the retained verdicts, the generic faithfulness judge also penalises communication acts: the C01 greeting is unsupported because no greeting text appears in the context; its new subject line and several exploratory questions/referral requests are also penalised for not being stated in the source. This demonstrates a task-fit concern for judging outreach as source-grounded question answering; it does not prove all low verdicts are wrong or remove the narrow packaging-company relevance concern. The raw scores remain unchanged. Separate diagnostics: `reports/extractive_revision_email_pairs.json` and `extractive_revision_email_diagnostic.json`. Exact source/research/recipient bindings were independently recomputed for all six emails without model calls.

## Limits and reproducibility

All first outputs, provider/parser errors, missing values and NA are retained. No metric prompts, thresholds or zero values were changed. Context precision is answer-conditioned: retrieval ordering did not change. Readiness uses source-only model relevance labels and does not establish useful actual collaboration, investigator availability, email deliverability or market demand. The packaging-film company fit remains a matter for expert review; model agreement is not proof. Prior and candidate output sets can have different scored denominators because a previous missing result is now returned. This is not a paired per-output statistical significance test.

Known new cost: $0.453664, additional cap $0.60. Offline audit verified 95 provider records and recomputed 24 actual RAGAS values, with zero API calls.

Files: `reports/extractive_revision.json`, `extractive_revision_branches.json`, `extractive_revision_verification.json`; protocol, frozen inputs, actual RAGAS inputs and evidence archive in `data/extractive_revision/`. Historical originals remain unchanged.
