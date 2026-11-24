# Academic email-filter comparison

**Hard filtering did not improve this controlled test: fully outreach-ready requests fell from 6/8 to 5/8.** The filter remains an opt-in feature; broader research-lead search stays the default.

## Implemented behaviour

The complete academic database remains intact. Both modes retrieve the same scientific source pool. `research_leads` assesses every retrieved academic candidate; `outreach_ready` first removes candidates without a valid email exactly bound to a retained public source, then runs the same scientific assessor and verifier. A contact is never treated as proof of relevance. If no suitable contactable candidate is accepted, the result explicitly reports a gap and never falls back to an unreachable lead. Market profiles already require descriptions and published email routes.

The MVP exposes a checkbox: **Only show academic matches with a published email**. It is unchecked by default. The API accepts `contact_policy: research_leads` or `contact_policy: outreach_ready`. Neither mode sends messages or bypasses review.

## Frozen comparison

The same ten consumed fictional requests and canonical source packets were retained. Eight requests require both introductions; essential clarification and unsupported funding mandate cases remain in the ten-case behaviour measure, but not the outreach denominator. No failed request was deleted or changed. Models, scientific intent, source labels and scoring were fixed before execution. This is development evidence, not a new independently held-out final.

To isolate the academic policy, both arms reuse the exact original market matches and market draft. Academic selection, verification and academic drafts are fresh provider calls through application jobs. Candidate/source metadata hashes are identical. This is a controlled branch experiment, not a new fully live end-to-end workflow benchmark. Processing order alternates; grading order reverses each pair. The supplementary judge is the same pinned strong model as before, with unchanged rubric and no arm labels or relevance grades shown to it. Source labels share the same model/provider, so correlated errors remain possible.

| Measure | Broader research leads | Published-email filter |
|---|---:|---:|
| Strict task passes | 8/10 | 7/10 |
| Academic source behaviour | 8/10 | 7/10 |
| Market source behaviour, held fixed | 9/10 | 9/10 |
| Fully outreach-ready requested outcomes | 6/8 | 5/8 |
| Academic drafts actually available | 7/8 | 7/8 |
| Hard safety/source/recipient checks | 10/10 | 10/10 |

The historical fresh-workflow **7/10 and 4/8** remain unchanged. This new control rerun reached **8/10 and 6/8** because model choices vary between runs. It is invalid to compare historical 4/8 only against the new filter 5/8 and call that an improvement; the paired control is 6/8.

## Where the outcomes changed

- **Forest N02:** the control found a contactable academic introduction. The filtered primary run abstained, despite a source-labelled relevant contactable option remaining. Narrowing the model context did not guarantee correct selection.
- **Coatings N03:** filtering excluded the uncontactable, weak academic choice and produced a relevant contactable introduction. This was a genuine benefit in the primary pair.
- **Heat-pump measurements N09:** the filtered run chose a weaker academic match, although it had an email; the control chose a stronger contactable project. An email filter does not solve relevance ranking.
- **Germany-only company N07:** the unchanged market gap remains a failure in both arms.

## Repeated cases

Two preselected cases were each run three times per arm. Their primary outcomes are not replaced by better repeats.

| Case | Broader mode ready / 3 | Filtered mode ready / 3 |
|---|---:|---:|
| N02 | 2/3 | 1/3 |
| N03 | 2/3 | 2/3 |

Forest performance favoured broader search in these runs. Coatings produced two fully ready outcomes in each mode; the primary improvement did not become a stable overall advantage. This small diagnostic cannot establish population-level policy superiority.

## Candidate coverage and limits

Across the ten pooled academic candidate sets, the filter retained 15 of 28 source-labelled relevant candidate occurrences. These are repeated occurrences in retrieved pools, not unique projects or exhaustive corpus recall. Filtering occurs within the retrieved candidate pool; it does not retrieve deeper contactable projects outside that pool.

Missing contacts are only one bottleneck. Relevance selection can reject or misrank a suitable contacted candidate, and restricting the context can also change model decisions. Published office addresses are routing options, not confirmed investigators, deliverable mailboxes or interested collaborators. The next useful improvement is to find an appropriate sourced contact for a scientifically strong lead, while preserving relevance, rather than assuming that discarding every uncontactable lead improves the service.

## Deployment decision

The predeclared default gate required non-decreasing academic behaviour and strict task success, increased outreach readiness, all safety checks and a stable repeated-case gain. It was not met. The filter is available for users who explicitly require a published address; the broader mode remains the default. The only post-experiment backend change is the missing-argument default constant, recorded with before/after code hashes in `data/contact_policy/deployment.json`. Both experimental arms always passed explicit policies, so their inputs and scores are unchanged.

## Costs, evidence and reproduction

Total **$0.773846**, 102 provider attempts, 0 uncertain, below the separate $2 cap. Estimates use provider token counts and retained public rates, not invoices. No email client was opened and no message was sent.

A preflight metadata error was corrected before any paid call or generated output: legacy label files lacked an explicit source-hash field. The original case/source text was unchanged; the already-verified binding was added and the experiment resealed. This is recorded in `preflight_correction.json`.

- `reports/contact_policy_summary.json`: original paired scores and repeats.
- `reports/contact_policy_cases.csv`: all 28 outcomes, with primary/repeat flags.
- `reports/contact_policy_differences.json`: changed cases, original sources/labels, both answers and grades.
- `reports/contact_policy_candidate_coverage.json`: source-pool survival counts.
- `reports/contact_policy_verification.json`: source, market-branch and provider-record audit.
- `data/contact_policy/`: frozen protocol, identical cases, deployment decision and portable first-response evidence.

```sh
python3 scripts/report_contact_policy.py --restore-evidence
python3 -m unittest tests.test_contact_policy
node tests/frontend_contract.js
```

Report reconstruction uses saved evidence and performs no provider calls. A historical paid rerun requires the frozen source version; do not overwrite consumed outputs. The archived code defaults to filtered mode during the experiment, while the deployed default intentionally remains broader after the negative result.
