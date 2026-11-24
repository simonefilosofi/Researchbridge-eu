# Two-minute presentation walkthrough

## Setup before presenting

Run the setup and launcher from README. Open http://127.0.0.1:8765.
Recorded examples and editable templates work with no API key. Do not click the
live AI search or AI drafting controls if you want to avoid provider spending.

## Happy path: thermal measurements

1. Click **Thermal measurements** under **Recorded walkthroughs**.
2. Say: "This is a selected real result saved from our earlier evaluation; we
   replay it for a stable demonstration."
3. Inspect Ghent University and Allengra SRL. Open details to show the original
   source quotation, proposed contribution, limitations and public email route.
   Ghent has an inspected logo; initials remain the fallback when no eligible
   organisation image exists. Logos are not a quality criterion.
4. Shortlist one or both. Choose **Draft email**, enter your name and institution,
   and choose the **source-based template**. The template includes the research,
   original evidence quotation, correct retained address and a tailored question.
5. Edit the message, tick the exact-message review confirmation and demonstrate
   that export becomes enabled. Opening an email app is a deliberate user action;
   the system never sends. You can stop before opening it during the presentation.

## Alternative: forest inventory

Click **Forest inventory**. The recorded result shows Ghent University and
Oy Arbonaut Ltd., each with an inspected brand asset and a public contact route.
The request concerns airborne laser observations, canopy/height estimation and
field-plot evaluation plus feedback on operational forestry workflows. Use the
same source inspection, shortlist and editable-template flow.

## Failure path

Explain that missing evidence or email is an explicit gap: the system does not
invent a researcher address, confirm data access or send automatically. A live
out-of-scope request may produce no supported matches or a clarification.
Do not claim a live outcome is deterministic. The saved four-case report includes
one deliberate unsupported case and its correct abstention, which can be shown
without new API calls.

## Live experimentation, separate from the recorded demo

For easy copy/paste, use `data/demos/F01.txt` (thermal) or `F02.txt` (forest). Both are fictional researcher requests. The exact abstracts are also retained in `data/demos/F01.json` and `F02.json` under
`run.abstract`, and are placed in the input when opening the walkthrough. You may
copy one and submit it as a new AI search with your own key. Model outputs can
change; recorded examples are not promises about the new execution.
