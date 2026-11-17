# Selective proposal verification

## Status

The critical verifier is implemented as a separate, explicitly invoked role. A user/caller selects one proposal; the verifier reloads canonical retained evidence, optionally searches locally for contrary context, and checks the enumerated claims. Discovery does not verify every candidate automatically.

The result is a source-bound judgment, with supported, contradicted or unverified labels. Market demand, cooperation and external resource access still require external evidence. Every report retains `outreach_authorised: false`; completion never grants permission to send a message.

## Select a proposal

First save an ordinary coordinated run to a JSON file. Then choose an available role and proposal index:

```sh
python3 scripts/coordinator.py \
  "Find comparable European university projects and investigate commercial forest-inventory applications." \
  --task "Few-label learning for forest LiDAR point clouds" \
  --output runtime/combined.json

python3 scripts/verify_proposal.py --run runtime/combined.json \
  --role scientific --index 0 \
  --proposal-version 1 --profile-version 1 \
  --output runtime/selected_verification.json
```

An industry proposal can be selected with `--role industry`. If the selected role has no proposal, selection fails before any verifier call. A valid proposal from a partially completed coordinated run can still be selected explicitly; the other role's failure remains visible in that run.

The coordinator also exposes `verify_selected_proposal(result, role, index, ...)` for the later interface. It invokes exactly the requested selection. The current raw-request router still covers scientific, industry, both and clarification; it does not automatically detect contradictions or start verification from vague free text.

A custom `--packet` file can provide a selected proposal, profile, explicit versions, a claim list and registered retained source references. The packet schema is validated before model calls.

## Claims and evidence

Automatic scientific packets enumerate the generated rationale as a mixed claim, and partner contribution/joint step as hypotheses. Industry packets enumerate the application, potential user, potential buyer and proposed validation step as hypotheses. These are field-level assessments, not exhaustive atomic decomposition of every sentence or every proposal field. Original claim text and kind are attached in the report by code.

A source reader accepts initial cited IDs and IDs found by its one optional targeted search. Academic references load complete original objectives, dates/status and participant metadata from the local catalogue. Industry references load attributed curated notes with publisher type, publication/retrieval dates and representation labels. The reader does not trust quotations copied into the proposal or fetch arbitrary URLs.

The verifier may perform one focused BM25 search across academic projects or a covered industry sector, then read at most two discovered sources. This permits a contrary-evidence check while keeping costs bounded. In the live development runs it chose to finish from cited evidence; the optional search path is covered by a control test, not demonstrated as improving live judgments.

Rules:

- Supported: the specific assertion follows from the retained evidence with its qualifications.
- Contradicted: an explicit incompatible statement is present.
- Unverified: evidence is missing, a material component is unsupported, or an outcome/offer remains hypothetical.

Absence alone does not establish contradiction. A project aim does not establish delivered results. Medical images do not automatically establish MRI modality; membership does not establish dataset ownership; consortium access does not establish external access; an existing product does not establish purchasing intent.

Source IDs are constrained to read records. Every enumerated claim must appear exactly once. Decisive labels need evidence; unverified labels need a remaining check. Hypothesis fields cannot be published as supported factual commitments. One visible correction is allowed before the run becomes incomplete.

Industry judgments are bounded by our curated representation. A supported vendor description remains self-reported, and checking a note does not independently verify the original publisher page or the world. Hypothetical work can remain a useful discussion item even when its outcome is unverified. Human review should distinguish a useful proposal from an unsupported factual assertion.

## Versions and stale results

Each packet has a proposal ID, proposal version, profile version, selected proposal content, profile content, enumerated claims and source references. Reports bind:

- the entire packet hash;
- proposal and profile hashes;
- the canonical content/metadata hash of every source actually read, including additional search evidence;
- the verifier prompt hash and resolved model.

`verification_is_current(report, packet)` returns false when the proposal, profile, versions, claims, references or retained source content/metadata change. Hashes detect content edits even if the caller forgot to increment a version. Store reports separately from the proposal being hashed; attaching a mutable report inside that same proposal would change its content.

This checks matching retained inputs, not live web freshness or identity/authentication. Version counters are supplied by the caller; automatic persisted proposal/profile version management and the interface remain future work. There is no automatic background reverification. An incomplete report never counts as current verification.

## Budget and failure behaviour

An explicit selection after discovery starts a linked run with defaults of four model attempts, four tool calls, one delegation, zero embeddings and a 60-second deadline. Normally it uses one source-read batch plus planning and judgment calls. One optional search adds a search and read; one output correction consumes another model attempt.

When invoked inside an already active run, the verifier uses that same budget. It cannot replace or reset it. Exhausted model/delegation/time allowance yields incomplete verification and no published checks. Shared request timeouts, failed-call accounting and unknown usage rules remain in force. No additional judge model is added to the application.

The role returns findings only. It does not create a new shortlist, rewrite the selected proposal, change the profile or send/approve email. Mock outreach and exact-message approval controls are the next implementation milestone.

## Actual evaluation

Nine synthetic source-inspected reference claims were fixed before API calls:

| Source/topic | Supported | Contradicted | Unverified |
|---|---:|---:|---:|
| Paediatric tumour project | Planned interpretable segmentation | — | MRI specificity; guaranteed external data access |
| Smart heat-pump project | Planned embedded sensing | Claim that sensing is excluded | Already deployed prototype |
| Forest-inventory note | Vendor-described field calibration | Claim that field reference data are never used | Named vendor buying commitment |

Final labels match **9/9** provisional references: three supported, two contradicted and four unverified. These are small, source-enriched assistant-labelled examples, not independent expert judgments or proof of general accuracy.

Two actual selected proposals from the combined coordinated run were also reviewed. The scientific review uses three model calls because one output correction was needed; the industry review uses two. All their enumerated claims ended unverified under the conservative policy. The scientific rationale contains a reasonable analytic relevance link that the model declines to certify; some remaining-check suggestions ask to confirm a plan already stated in the proposal. These are possible over-cautious/unhelpful objections. They must be evaluated by a person rather than treating every unverified label as rejection.

The initial real scientific review hit the 350-token planning allowance and safely returned incomplete. The planning schema now bounds reason/query lengths and provides 500 output tokens; the original result remains recorded. The initial reference labels already matched 9/9. All actual calls, including that truncation, revised requests and correction, cost approximately **$0.01173** at public rates. No new embeddings were created.

As in earlier milestones, real OpenAI HTTP responses were captured with the permitted curl client, then processed by production code with real retained-source loading. Replay times exclude network. Uninterrupted ordinary Python HTTP and end-to-end latency remain unverified in the restricted agent environment.

All **70 unit/control tests pass**, including selected-only invocation, source permissions, complete claim coverage, unregistered citations, hypothesis constraints, budget exhaustion, canonical reloading and stale report invalidation after input/source changes. The optional targeted-search evidence is included in source-version binding.

## Files and reproduction

- `scripts/verify_proposal.py`: packet selection, canonical evidence, bounded verifier, citation checks and stale-result check.
- `scripts/coordinator.py`: explicit selected-proposal entry point; discovery behaviour unchanged.
- `scripts/evaluate_verifier.py`: fixed-reference and actual-selected-proposal evaluation; no model judge.
- `tests/test_verify_proposal.py`: selection, evidence, budget and version controls.
- `data/evaluation/verification_cases.json`: fixed reference claims and expected labels.
- `reports/verification_initial.json`: initial source-label checks and incomplete real-proposal run.
- `reports/verification_evaluation.json`: final judgments, original claim text, budgets and qualifications.
- `reports/verification_api_usage.json`: actual provider usage and estimated cost.
- `runtime/verification_api_replay/`: local public payload/reply captures, with no auth configuration, excluded from Git.

```sh
python3 scripts/evaluate_verifier.py --output runtime/new_verification_evaluation.json
python3 -m unittest discover -s tests -v
```

The evaluator makes paid calls and uses the retained coordinator integration report for the two selected-proposal examples. Inspection of source labels, false objections and practical remaining checks is still required. The next step is editable outreach drafts with mocked submission and exact-version/hash approval; actual stakeholder evidence remains necessary for market validation. The HTML interface stays last.
