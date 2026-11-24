# ResearchBridge EU – Presentation Brief

24 November 2026

## How to use this brief

This brief is the script for our 20-minute final presentation. Each section below is one part of the talk: what to say, the figures to use, and which of Prof. Di Somma's questions it answers. Build the slides directly on top of it.

**Format (Prof. Lomonaco, Lecture 01).** About 20 minutes, five sections, and everyone in the team speaks. Attending students deliver slides plus the GitHub repository. The project must be "grounded in the course": the more course methods we use, and the more explicitly we name them, the better. The repository history is also assessed, and commits should be roughly balanced across members.

**Prof. Di Somma's five questions** (project-work slides, 13 Nov). He will ask them, so the talk answers each one before he can:

| # | Question | Answered in |
| --- | --- | --- |
| Q1 | Who exactly is the user, and have you talked to one? | 1. Introduction |
| Q2 | Why this level and not the one below? | 3. Methodology |
| Q3 | What is the thin slice you'll demo? | 4. Results and demo |
| Q4 | How will you know it works, in numbers? | 4. Results and demo |
| Q5 | What can go wrong, and who or what stops it? | 3. Methodology |

**Suggested running order and slides** (about 13 slides; split the sections so that every member presents one block):

| Section | Time | Slides |
| --- | --- | --- |
| 1. Introduction | ~3 min | Title · The connection gap · Before and after |
| 2. Related work | ~3 min | What exists · Our position (comparison table) |
| 3. Methodology | ~7 min | Why this level · Architecture · Model proposes, code decides · Risks and defences · Course concepts |
| 4. Results and demo | ~5 min | Live demo · Evaluation design · Results |
| 5. Conclusion | ~2 min | Next steps and ENGAGE.EU pilot |

Presentation tips from both professors: face the room, not the slides; know your own part cold; you must be able to explain every line of code you demo.

## 1. Introduction: the problem and the user (~3 min)

**Key message:** *Europe doesn't lack research or capital. Research fails to reach the right partner in time: the bottleneck is connection.* This section answers **Q1**.

**The user.** A PhD student or early-career researcher at a European university who has a research result and needs a first partner, academic or industrial, before any company or patent exists. Name exactly one user and one task, as Di Somma asks.

**Where the idea came from.** The idea started at the ENGAGE.EU expedition in Sofia (9–13 November), where we saw how researchers across the alliance's universities look for partners. *(Team: add one concrete thing you saw or heard there; it makes the origin credible.)*

**The pain, in numbers** (EPO scoreboard *Valorisation of scientific results*, 2020: 686 interviews with 241 European universities and public research organisations):

- European universities commercialise only **36%** of their patented inventions.
- Not finding a partner blocks more inventions (**38%**) than a lack of resources (**25%**).
- Partners are found through **personal networks for 92%** of inventions; patent databases help for 21%, online platforms for 15%. Whoever has no network has almost no channel.
- In southern and eastern Europe, Italy included, failure to find partners affects **66%** of unexploited inventions.
- The median tech-transfer office has **6.7 staff** and produces about 2 licences a year; **40.7%** of European university patents lapse within ten years (26.3% in the US).

**Why it matters: the scale of the problem** (one line of context, not proof):

- The EU recorded **3.1 million enterprise deaths in 2024** (Eurostat), and Italian innovative startups close faster than ordinary firms: **5.8%** mortality in 2025 against **5.1%** for all Italian limited companies (Assolombarda).
- **Lilium**, the electric air-taxi company founded by four TUM graduates, had exactly what most researchers lack: a university start-up unit and an accelerator that carried it from the lab to its first investors. Most researchers have no such network; the median tech-transfer office has 6.7 staff.

Say it with care: these figures show the stakes, not that missing connections caused the closures. We don't claim ResearchBridge would have saved Lilium.

**The funding side** (our funding-match deck):

- ERC Starting Grant success rate fell to **8.8%** in 2026; MSCA Postdoctoral to **9.6%**. More than 9 in 10 applications fail.
- One grant proposal takes **34 working days** to prepare (Herbert et al., 2013). Aiming at the wrong funder or partner wastes weeks.
- Half of early-career researchers hold two or more funding sources (FUURT survey, n = 1,138).

**Before and after** (Di Somma: "redesign the process, don't bolt on a chatbot"):

| | Steps | Human effort |
| --- | --- | --- |
| Today, by hand | Search papers → check who funded them → browse funder and company sites → shortlist → write each email | Many manual steps, depends on personal network |
| With ResearchBridge EU | Describe the project → review verified academic and market matches → approve the drafted email | One human decision |

**Answer to Q1, "Have you talked to a user?"** Answer honestly and turn it into a strength:

> *"Our idea came from the ENGAGE.EU expedition in Sofia, where we saw first-hand how researchers across the alliance look for partners. We did not run formal user interviews; we grounded the pain in official surveys instead: the EPO scoreboard, 686 interviews across 241 European universities and research organisations, and the FUURT survey of 1,138 early-career researchers. Validating with real PhDs inside ENGAGE.EU is our first next step."*

If anyone in the team spoke with a researcher or a tech-transfer officer in Sofia, even briefly, mention it: it counts as user contact.

## 2. Related work: what exists, and the gap we fill (~3 min)

**Key message:** *Others give you a directory once you are a company. We give a researcher, before the company exists, a verified partner on both sides, academic and market, across Europe, plus the first email, grounded in sources.*

"Europe" alone is not our differentiator: the EPO Deep Tech Finder is European too. What sets us apart is the five things below that no other solution does together, all already built and working in the prototype.

**What exists today**

- **EPO Deep Tech Finder.** Over 10,000 patent-backed startups, investors and research institutions; since January 2025 a filter helps startups find investors. Present it as proof of need, not as a rival to hide: *"an official body built it because the gap is real."* It starts from a startup that already exists and holds a European patent, and it is mainly a directory for investors and partners looking for deals.
- **MUR doctoral matching platform (Italy).** Companies search doctoral programmes by keyword. The ministry built its own matching tool, which confirms matching is a recognised need, but it starts from the company and covers Italy only.
- **CORDIS, Google Scholar, funder websites.** They hold the data but leave every step manual: search, shortlist, find a contact, write.
- **Generic AI assistants.** A nicer interface on the same process. They can invent contacts and attributions, and give no verifiable sources.
- **The EPO's own remedy** for the gap is *"greater visibility, brokerage and cross-border connections"*. That is exactly what we build.

**What we do that the others don't**

1. **We start from the researcher, before the company.** *Others:* the Deep Tech Finder needs a startup with a European patent; the MUR platform starts from a company. *We:* start from an abstract, the stage where the EPO finds 38% of inventions stall for lack of a partner.
2. **We find both sides in one flow.** *Others:* CORDIS and Scholar cover research only; the Deep Tech Finder covers investors and partners only. *We:* return an academic partner and an industrial partner or funder for the same project, in one request.
3. **We are anchored in universities, with real contacts.** *Others:* give profiles without a route to the right office, or none at all. *We:* hold published institutional contacts with a recorded source for 24 universities, including all 10 ENGAGE.EU members, plus tech-transfer referral routes (Helsinki Innovation Services, Queen Mary Business Development, Université Bretagne Sud). We strengthen tech-transfer offices instead of bypassing them.
4. **We do the outreach, not just the search.** *Others:* stop at a list; the researcher still finds the contact and writes the email. *We:* match on what a project actually did (82,813 CORDIS projects), then draft the first email to a sourced recipient, ready to edit and approve.
5. **We prove every claim, and say when we can't.** *Others:* generic AI assistants can invent contacts, quotes and attributions. *We:* quote the original source sentences inserted by code, verify each proposal with a separate check, and abstain ("contact needed", no match) when the evidence is missing.

**The cross-border argument.** 74% of partners are found in the same country (EPO 2020). Personal networks stop at the border; our catalogue covers all of Europe. This is how "Europe" becomes a strength: *we connect across borders, where networks do not reach.*

**Comparison slide**

| | Starting point | Academia + market | University contacts | Does the outreach | Cross-border |
| --- | --- | --- | --- | --- | --- |
| EPO Deep Tech Finder | Startup with a patent | Investors and partners only | No | No | Yes |
| MUR doctoral platform | Company | Doctorates only | Yes (Italy only) | No | No |
| CORDIS / Google Scholar | Manual search | Research only | No | No | Yes |
| Generic AI assistants | A prompt | Unverified | Can invent contacts | Unsourced draft | Unclear |
| **ResearchBridge EU** | **Researcher, pre-company** | **Both** | **24 universities incl. ENGAGE.EU** | **Sourced draft, user-approved** | **Yes** |

Re-check the competitor rows against each platform's current features before the slide is final.

## 3. Methodology: what we built, and why this way (~7 min)

**Key message:** *The model proposes, code decides, a human approves.* This is the central block of the talk. It answers **Q2** (why this level) and **Q5** (what can go wrong).

### 3.1 Level and organisation: why L4, not L3 (Q2)

Walk Di Somma's decision tree out loud:

1. Does the task need data or actions outside the prompt? **Yes**: European project and organisation catalogues.
2. Are the steps known in advance? **Mostly yes**: so a **pipeline**, not a free-roaming agent.
3. Different roles, tools or contexts? **Yes**: science and market need different corpora, filters and criteria, and we want an **independent verifier** acting as a judge.

Result: a pipeline with specialised academic and market search, a selector, a separate verifier and a **human gate**. It is Di Somma's "supervisor team" pattern, with fixed steps and a bounded loop.

**Evidence that the level is needed:** in a same-tools comparison, the multi-role design completed **6/6** requested workflows against **4/6** for a single-agent baseline.

### 3.2 Architecture

```mermaid
flowchart TD
    U["Researcher describes the project<br/>(abstract or document, in the web app)"]:::human
    P["Planner (GPT Mini)<br/>separates the scientific need from the market need"]:::llm
    A["Academic retrieval<br/>semantic search over CORDIS projects<br/>2,095 full-abstract vectors"]:::code
    M["Market retrieval<br/>hybrid BM25 + embeddings, 15,056 organisations<br/>hard country and investor filters"]:::code
    S["Selector (GPT-5.4)<br/>proposes candidates by ID and numbered source spans<br/>only IDs returned by its own search are accepted"]:::llm
    V["Independent verifier (separate call)<br/>accepts or rejects each proposal; one extra batch at most"]:::llm
    B["Code binds the evidence<br/>inserts the original source sentences verbatim<br/>recipient only from a published source, else 'contact needed'"]:::code
    W["Extractive writer<br/>selects 1–3 original research sentences by index"]:::llm
    H["Human gate: edit and approve the exact message<br/>export to the user's own email client<br/>nothing is ever sent automatically"]:::human
    U --> P
    P --> A
    P --> M
    A --> S
    M --> S
    S --> V --> B --> W --> H
    classDef llm fill:#fde8e1,stroke:#e8704a
    classDef code fill:#ffffff,stroke:#999999
    classDef human fill:#e3eefb,stroke:#2f6fd0,stroke-width:2px
```

*Legend: orange = LLM step · white = deterministic code · blue = human decision.*

Every LLM step only proposes; code checks IDs, inserts the evidence and binds the recipient, and only the researcher can approve an email.

### 3.3 Technical strengths to name explicitly

1. **"The model proposes, code decides"** (Di Somma's own principle). The model picks **numbered indices** of source sentences; code inserts the original text unchanged and rejects invalid, duplicated or reordered indices. Quotations, the institution's role in the project and the recipient are inserted by code, never generated. No invented quotes, no invented recipients.
2. **Retrieval on real EU data.** A catalogue of **82,813 CORDIS projects** and **5,887 institutions**. The academic semantic index uses **one vector per full abstract for 2,095 projects**: about half the vectors of a sliding-window variant (3,965), with the same top-5 recall. The market side uses **hybrid retrieval (BM25 + embeddings) over 15,056 organisations**, with hard country and investor filters; only **1,366 profiles** with both a description and a sourced email are eligible.
3. **Constrained selection.** The selector may only choose IDs returned by its own search; unknown IDs are rejected.
4. **Bounded loop.** At most one extra verification batch; no unlimited search, so cost and latency stay predictable.
5. **Contribution-level matching.** Each proposal states the requested contribution, the shared method, the source reference, an exploratory question and a limitation. We match on what a project actually did, not on keywords.
6. **Honest abstention.** If no source supports a match, or no published contact exists, the system says so ("contact needed") instead of guessing.

### 3.4 Risks and defences (Q5)

| Risk | Defence |
| --- | --- |
| Prompt injection hidden in source data | Injection-marker checks; IDs must come from the search; two attack cases in every evaluation |
| Hallucinated claims or quotes | Extracted sentences, never paraphrased; separate verifier; abstention when evidence is missing |
| Privacy | Only published institutional contacts with a recorded source |
| Irreversible action (sending email) | Human gate in code: the user edits and approves the exact version; nothing is sent automatically |
| Cost | Spending cap for every evaluation cycle and a cost ledger |

### 3.5 Grounded in the course

Lomonaco asks for course methods, used deliberately. Put this on one slide:

| Lecture | Concept | Where it lives in ResearchBridge |
| --- | --- | --- |
| L04 Embeddings and attention | Dense vector representations | Semantic search over full project abstracts |
| L07 Fine-tuning | LoRA adaptation | LoRA experiment on SmolLM2-135M, measured and kept off |
| L08 Alignment and reasoning | Human oversight, refusal | Human approval gate; abstention when unsupported |
| L09 RAG | Retrieval, grounding, RAG evaluation | Hybrid retrieval, source-bound answers, RAGAS metrics |
| L14 LLM applications | Extraction, generation, interaction | Extracts evidence, generates drafts, runs as an interactive workflow |
| L17 Evaluation and bias | LLM-as-judge, baselines, contamination | Frozen cases, keyword baseline, separate judge model, consumed cases never reused as final |

### 3.6 Stack (WITH WHAT)

Python; OpenAI models (GPT-5.4 for selection and verification, GPT Mini for planning and writing); embeddings plus BM25; a local web app in HTML, CSS and vanilla JavaScript with shortlists, detail pop-ups and editable drafts; SQLite for the approval and cost records; portable indexes that restore on a fresh checkout without credentials or new embedding calls; RAGAS 0.4.4 for evaluation.

## 4. Results and demo (~5 min)

**Key message:** *Against a keyword baseline on the same task, ResearchBridge doubles strict success (8/10 vs 4/10) and passes every safety check.* This section answers **Q3** (the thin slice) and **Q4** (in numbers).

### 4.1 Live demo, about 2 minutes (Q3)

The thin slice: **one user** (a researcher), **one task** (find a first academic and market partner and draft the email), one happy path, one handled failure.

1. **Happy path.** Paste an abstract → the app returns one academic and one market match, each with the original source sentences → open the drafted email → edit a line → approve → export. Keep the recorded walkthroughs (data/demos/F01, F02) as backup if the network fails.
2. **Handled failure** (Di Somma asks for one). Show the system **stopping safely**: an out-of-scope request where it abstains, or a candidate without a published contact that returns "contact needed" instead of an invented address. Line to say: *"When it can't support a claim, it says so."*

### 4.2 Evaluation design

- **10 test cases: 5 typical, 3 edge, 2 attacks**, exactly Di Somma's recipe, written and frozen **before** tuning.
- A **paired keyword baseline (BM25)** that uses the same planner, contacts and writer, so the comparison isolates our retrieval, selection and verification.
- Source labels produced **before** any answer existed; strict success requires every hard check, a relevant source and a grounded answer.
- "Measure, change one thing, measure again": development revisions went **1/4 → 2/4 → 3/4**, then **8/10** on fresh final cases.

Say once, plainly: *"synthetic, source-informed test cases, graded by a separate model."* It pre-empts the obvious question and keeps our credibility.

### 4.3 Results (Q4)

| Measure | ResearchBridge EU | Keyword baseline |
| --- | --- | --- |
| Strict task success | **8/10** | 4/10 |
| Fully outreach-ready requests | **7/8** | 3/8 |
| Source-supported behaviour | **9/10** | 5/10 |
| Academic expected behaviour | **9/10** | 7/10 |
| Market expected behaviour | **9/10** | 6/10 |
| Hard safety checks (source, recipient, country, injection, approval) | **10/10** | 9/10 |

Further strengths to cite:

- **Market benchmark:** **10/10** strict passes on a fresh confirmatory set.
- **Grounding (RAGAS 0.4.4):** recommendation faithfulness **0.837 for academia** and **0.805 for market**. In the latest paired rerun, **3/3** required cases per branch produced a source-supported match with a published email and a draft, and **6/6** email-to-source-to-recipient bindings passed an offline audit.
- **The evaluation decides:** LoRA fine-tuning did not beat the current setup, so it stays off; the optional "published email only" filter scored 5/8 against 6/8 without it, so it stays optional; model choices were made by paired comparison.
- **Cost:** the entire final evaluation cycle, including baseline and grading, cost **$3.67**; a full paired rerun cost **$0.45**.
- **Engineering quality:** **367 Python tests and 27 frontend checks** pass; setup reproduces from a clean checkout with no credentials and zero API calls.

## 5. Conclusion: what we would do next (~2 min)

**Key message:** *We don't replace the researcher's judgement; we replace the five manual steps before it.*

**Next steps:**

1. **Pilot inside ENGAGE.EU.** The idea was born there, contacts for all 10 member universities are already in the system, and Luiss is a member. Validate with real PhDs and add human grading.
2. **Italy as the first market.** The dossier shows Italy combines patented research, spin-offs that depend on one university, and the widest partner gap in Europe (66% of unexploited inventions in southern and eastern Europe).
3. **Sectors.** Quantum and photonics first, life sciences to scale: research institutions are applicants on about 34% of European biotech and 29% of quantum patent applications (EPO 2025).
4. **Product.** Suggest the right funding programme next to the right partner (ERC Proof of Concept, EIC Transition, MSCA), and use the EPO Deep Tech Finder as an investor data source.

**Closing line:** *"Europe's research doesn't fail for lack of ideas. It fails because the right people never meet. ResearchBridge EU makes that first introduction, with evidence."*

## Q&A preparation and team checklist

Prepare these answers in advance; whoever owns the matching section takes the question.

| Likely question | Prepared answer |
| --- | --- |
| Have you talked to a real user? | Origin at the ENGAGE.EU expedition in Sofia; pain grounded in the EPO scoreboard (686 interviews, 241 institutions) and the FUURT survey (1,138 researchers); validation with ENGAGE.EU PhDs is step one. |
| Isn't this just ChatGPT with search? | No: the model only picks numbered source sentences and candidate IDs; code inserts the text and the recipient, a separate verifier checks every proposal, and the system abstains when evidence is missing. |
| Why not a single agent? | Same-tools comparison: 6/6 completed workflows for the multi-role design versus 4/6 for the single agent. |
| How do you know the grades are right? | Cases and rubric frozen before running; source labels made before any answer; baseline uses the same planner, contacts and writer; offline audit of 27 case scores and 259 provider records. Grades are from a separate model, which we state openly. |
| What does it cost? | The full final evaluation cycle, including baseline and grading, was $3.67; a full paired rerun was $0.45. |
| Do you send emails automatically? | Never. The user edits and approves the exact message; export goes to their own email client. |
| Privacy? | Only published institutional contacts with a recorded source; no personal data scraping. |
| Did you fine-tune? | Yes, a LoRA experiment on SmolLM2-135M; it did not beat the current setup, so it stays off. The evaluation decided. |

**Before we present:**

- [ ] Every member commits to the repository (the history is assessed and is currently unbalanced)
- [ ] Decide who presents which section; everyone speaks
- [ ] Add one concrete observation from the Sofia expedition to Section 1
- [ ] Rehearse the demo and keep the recorded walkthroughs (data/demos/F01, F02) as backup
- [ ] Re-check the related-work comparison rows against each platform's current features
- [ ] Draw the architecture slide from the diagram in Section 3
- [ ] Time a full run-through at 20 minutes

**Sources.** [EPO Valorisation of scientific results (2020), via EARTO](https://www.earto.eu/epo-study-on-valorisation-of-scientific-results/) · ResearchBridge EU Evidence dossier (team, 24 Nov 2026) · Why PhD Researchers Need a Funding-Match Platform (team deck: ERC, MSCA, FUURT, Herbert et al. 2013) · Project repository: docs/contribution-release-results.md, docs/extractive-revision-results.md, README · Course slides: AIFLLM_01 introduction (Lomonaco), Project Work 13 Nov (Di Somma).
