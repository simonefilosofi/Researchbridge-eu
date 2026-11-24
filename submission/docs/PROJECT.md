# ResearchBridge EU

## Business purpose

University researchers and innovation teams need to identify relevant academic
collaborators and organisations that might help investigate market potential.
Public evidence is dispersed across project descriptions and organisation sites;
finding a topical name alone does not establish a useful contribution or contact.

The prototype targets European university innovation teams helping researchers
move from a technical abstract to a small, evidenced shortlist and exploratory
outreach. A prospective university subscription or paid pilot is a business-model
hypothesis, not demonstrated revenue or willingness to pay. The broad research
coverage supports discovery; the launch sector still needs customer validation.

Potential value is less manual screening and clearer first contact. Neither time
savings nor demand has been measured with real users. The product investigates
market potential; actual validation requires stakeholder responses and evidence.

## User journey

1. Paste an abstract or upload a research description; inspect the extracted text.
2. Choose collaboration, validation or funding intent.
3. Retrieve and assess academic and market matches, with source quotations,
   participation roles, location, public contact routes and available branding.
4. Inspect details and shortlist useful matches.
5. Generate a draft using the research context and source-bound recipient facts.
6. Review and edit the recipient and message; deliberately open the email-client
   draft. Sending is a separate user action. The system never sends autonomously.

The enabled matching policy is shipped explicitly in `data/matching_policy.json`.
An optional published-email filter restricts academic assessment to contactable
candidates. It is off by default because its controlled experiment did not improve
overall success. Missing contacts remain explicit; no address is invented.

## Technical implementation

Python standard library, SQLite/FTS5 and HTML/CSS/JavaScript. No Streamlit or
training stack is required. Existing document embeddings use OpenAI
text-embedding-3-small (1,536 dimensions). Cached vectors are shipped; live query
embeddings and reasoning require a configured paid provider connection.

The planner separates scientific needs from market needs. The scientific branch
uses development-selected semantic retrieval over CORDIS-derived objectives and
assesses complementary research contributions. The market branch uses lexical
and dense retrieval over organisation descriptions, with geography and role
constraints. Each has a selection and verification role. Current selection and
verification use GPT-5.4; planning and project-summary writing use Mini.
Numbered original source spans bind published quotations to unchanged evidence.
A documented requested activity must support each proposal. Unverified market input/method compatibility is disclosed as exploratory and a material gap still blocks publication. These are distinct
roles and tool contexts; no model weights are trained for this workflow.

The writer selects 1–3 indexed original research sentences without rewriting them. Code validates the indices and inserts these exact sentences, literal source facts and public
recipients into editable drafts. Institution participation in a consortium never
proves ownership of all methods or access to datasets. Source-linked evidence,
explicit gaps, bounded provider budgets, input limits and human review gates
address hallucination, contact errors, prompt injection, privacy and cost risks.
No autonomous real sending is implemented.

The local demonstration uses lexical retrieval and editable templates, and is
labelled as local source search without AI assessment. It is not equivalent to
the live, evaluated RAG workflow. Scientific and market specialists orchestrated
by the planner support the course's multi-agent design; this does not establish
that multiple agents outperform every single-agent alternative.

## Scope and limitations

2,095 academic projects and 1,351 searchable market profiles with sourced email
routes are delivered as a frozen curated snapshot. Descriptions are project
objectives or organisation descriptions, not necessarily full papers. Scheduled
dates and signed status are activity proxies, not proof of current activity.
Refresh is a planned explicit maintenance operation, not an implemented guarantee.
Logos appear where an inspected display-eligible asset exists; otherwise initials
are shown. Branding does not imply affiliation or endorsement.

The main remaining weaknesses are scientific-fit selection, appropriate academic
contact coverage and output stability. Evaluation uses fictional requests and
model labels/grades; it is not independent human or production validation.
