# Outreach, approval and saved application state

The backend now supports selected proposal → email draft → saved edit → explicit exact-message approval → mock submission. It uses Python's standard library and the existing inexpensive OpenAI generation model. No real email transport is connected. The interface remains the last implementation phase.

## What the model does

Select one scientific recommendation or industry opportunity from a saved coordinator result. Complete its proposal verification first. The bounded drafting function receives the stated research, selected proposal and claim reviews; it does not receive the recipient address. It makes one structured generation call, with no automatic retry, under a one-model-call budget and a 30-second deadline (25-second request timeout). An active outer budget is reused rather than reset.

The prompt asks for a short English first-contact message. It prohibits invented affiliations, resources, agreement to collaborate or customer demand. Unverified hypotheses must become questions or possible work; contradicted claims must not become assertions. A completed proposal review can contain unverified claims: reviewing a hypothesis does not prove it, and need not prevent an exploratory invitation.

Generation creates a **DRAFT**, never an approval. The caller supplies one recipient address; its identity, current affiliation and willingness to receive outreach remain unverified. A bounded registered-source contact path is now available; see [contact discovery](contact-discovery.md). It does not cover the full catalogue. Saved suggestions require `--contact-id` and `--confirm-contact`, with the exact suggested address. Manual recipient entry remains supported. The user must inspect the proposed recipient and every sentence in the final message. Proposal verification covers enumerated proposal claims, not all claims in subsequently edited email text.

## Saved state

`scripts/application_store.py` stores runs, selected proposal/profile/review contexts, message versions, mock attempts and audit events in `runtime/application.db`. This is separate from `runtime/researchbridge.db`: rebuilding the evidence catalogue atomically must not erase messages or approvals. Both are local SQLite files, with no database service or ORM. Runtime files are ignored by Git; back up application state separately if it matters. They contain research and message text in plaintext and have no multi-user access controls.

Coordinator CLI runs are saved before execution and retain completed, partial, incomplete, failed or interrupted outputs/statuses. Outreach imports a saved coordinator result idempotently, retains its selected packet and review, and records the generation run. Backend functions can use `ApplicationStore.execute_run` to obtain the same persistence; calling the pure `run_coordinator` function alone does not save history.

Each edit creates a new content version. Recipient, subject and body are immutable within a version; lifecycle fields can change. Their canonical JSON representation is hashed with SHA-256. Whitespace is significant; reviewed content is never silently normalised. Recipient edits count as content edits. Subjects reject line breaks/control characters; recipients must be one bare address. This prototype supports neither attachments nor multiple recipients.

Approvals also bind the active proposal/profile/review context. A changed context clears existing approval, even while new verification is pending. Retained source hashes are checked again before draft creation, approval and the first submission attempt. An email generated while context changes cannot be saved against the new context. These checks detect changes to retained material; they do not demonstrate live website freshness or the truth of that material. Refreshing evidence concurrently with an in-progress submission is outside this local prototype's operating model.

Context changes must be registered using `update_selection` or the `update-context` command. Editing arbitrary external JSON files is not an automatic application update. After re-verification, edit/save a new message version against the active context and review it again. Local stored verification reports are trusted application artifacts, not signed certificates or cryptographic proof of a human review.

## State transitions

| State | Meaning and next action |
|---|---|
| DRAFT | Generated or edited; cannot submit. Inspect the exact saved version. |
| REVIEWED | Explicit confirmation binds the current version, content hash and context. A subsequent edit creates a new DRAFT. |
| SUBMITTING | A unique operation was committed before invoking the mock provider. Duplicate requests return that operation. |
| ACCEPTED | Mock provider reported acceptance. Content is frozen. **No email was delivered or attempted.** |
| FAILED | Mock provider rejected the operation. Repeating submission returns the same failure; a deliberate new edit/version and approval are required for another attempt. |
| UNKNOWN | A timeout or interrupted submission left acceptance uncertain. No automatic retry or editing is allowed. Check the operation record and explicitly resolve it first. |

SQLite `BEGIN IMMEDIATE` transactions make the initial claim exclusive across connections. Duplicate requests reuse the saved operation, including when its outcome is failed or unknown. The provider receives only the frozen saved snapshot. Deduplication applies to an exact message version and, at draft creation, the selected proposal plus exact recipient string. It is not a universal duplicate detector across independently imported runs or alternative spellings of the same address.

`recover` is an explicit maintenance action: use it only after the previous worker has stopped. It marks unfinished runs interrupted and SUBMITTING messages UNKNOWN. Starting a second connection does not invoke recovery or disturb active work. Recovery never resends. `resolve-unknown` records an explicit caller report after checking mock/provider records; it cannot independently discover what happened. Resolving as failed still requires a new version and approval for another attempt.

## Commands

Run from the repository root. `--db` goes **before** the subcommand. The default is `runtime/application.db`. The coordinator and verifier commands in their respective guides produce the input files below. Replace example values with the IDs, version and hash printed by the preceding command; never use an old hash after editing.

```sh
# Select a verified scientific proposal and generate/save its first draft.
python3 scripts/outreach.py draft \
  --run runtime/coordinated.json --verification runtime/verified.json \
  --role scientific --index 0 \
  --recipient researcher@example.org --sender 'Demo Researcher'

# View the exact saved version before editing or approval.
python3 scripts/outreach.py view --id MESSAGE_ID

# Save body text in runtime/email-body.txt, then create a new immutable version.
python3 scripts/outreach.py edit --id MESSAGE_ID --version 1 \
  --recipient researcher@example.org --subject 'Exploratory research discussion' \
  --body-file runtime/email-body.txt

# Review the returned recipient, subject and body; explicitly approve that version.
python3 scripts/outreach.py approve --id MESSAGE_ID --version 2 \
  --hash CONTENT_HASH --confirm-reviewed

# Local simulation only; a repeated click reuses the saved operation.
python3 scripts/outreach.py mock-send --id MESSAGE_ID --version 2 --hash CONTENT_HASH
python3 scripts/outreach.py history
```

Use `--role industry` for an industry opportunity. `--outcome rejected` or `--outcome timeout` simulates a failure on the **first** submission of a reviewed version. Changing the simulation outcome on a duplicate call cannot change the saved operation.

```sh
# Register changed proposal/profile context immediately, including a pending review.
python3 scripts/outreach.py update-context --selection SELECTION_ID --packet runtime/updated-packet.json
# Register its completed new verification; save/review a new email version afterwards.
python3 scripts/outreach.py update-context --selection SELECTION_ID \
  --packet runtime/updated-packet.json --verification runtime/updated-verification.json

# Only after the previous process has stopped:
python3 scripts/outreach.py recover
# Only after checking the operation record; this is a caller assertion, not an automatic check:
python3 scripts/outreach.py resolve-unknown --id MESSAGE_ID --version 2 \
  --resolution failed --confirm-checked
```

The generation/agent tool sets expose no approval or submission tool. Confirmation is an explicit CLI caller action; there is not yet an authenticated browser approval flow. The future HTML interface must call these same backend guards and cannot treat model output as consent.

## Evidence from this milestone

- **89 tests pass**, including 19 outreach tests for exact approval, stale edits, modified context/source bindings, header injection, corrupted stored content, concurrent duplicate clicks, timeout, explicit resolution and crash recovery.
- One real `gpt-5.4-nano-2026-03-17` email was generated from an existing source-bound scientific proposal. It was edited to state the user's research directly and add the source URL, explicitly approved, and submitted to the local mock provider. All **10 predeclared control checks** passed; reopening SQLite retained the result, and duplicate submission produced one saved mock attempt.
- The call used 2,043 input and 243 output tokens, estimated **$0.00071235** using previously recorded public list rates. No embeddings, second model or retries were needed for drafting.
- Sandbox transport used curl for the actual API request and replayed its exact response through production generation/persistence code. This verifies a real provider output and backend controls, not uninterrupted Python network access or end-to-end live latency.

See [workflow report](../reports/outreach_development.json), [predeclared checks](../reports/outreach_expected_checks.json) and [usage record](../reports/outreach_api_usage.json). This is one development example plus deterministic control tests. It does not establish general email quality, response rates, successful collaboration, actual delivery or market demand. Independent backend quality evaluation and teammate reproduction still precede the HTML interface.
