"""Build a separate, allowlisted professor submission without changing development files."""
import argparse, ast, gzip, hashlib, json, shutil, sqlite3, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def dependencies():
    pending = ['web_app', 'prepare_release']; found = set()
    while pending:
        name = pending.pop(); path = ROOT/'scripts'/(name+'.py')
        if name in found or not path.is_file(): continue
        found.add(name)
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import): pending.extend(a.name.split('.')[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module: pending.append(node.module.split('.')[0])
                pending.extend(a.name for a in node.names)
    return ['scripts/'+name+'.py' for name in sorted(found)]

def build(target,candidate=False,revision=False):
    if revision:candidate=True
    # Never attach an older quality score to newly changed application code.
    protocol = json.loads((ROOT/'data/contribution_release/protocol.json').read_text())
    changed = [name for name,digest in protocol['hashes'].items() if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
    if changed and not candidate: raise ValueError('The working tree contains an unevaluated candidate. Use --candidate for a clearly labelled new delivery; historical scores will not be assigned to it.')
    target = Path(target).expanduser().resolve()
    if target.exists(): raise ValueError('Destination already exists; choose a new folder.')
    if target.is_relative_to(ROOT): raise ValueError('Use a separate folder outside the development repository.')
    files = dependencies() + ['run.sh', '.env.example', 'scripts/verify_submission.py', 'scripts/restore_submission_assets.py',
        'data/release/academic_assets.zip', 'data/release/academic_assets_manifest.json',
        'data/expanded/strategy_selection.json', 'data/expanded/industry_evidence.json',
        'data/workflow_repair/selected_configuration.json',
        'data/academic_contact_entities.json', 'data/academic_contact_sources.json',
        'data/web_contact_sources.json', 'data/contact_sources.json',
        'data/organisation_logos.jsonl.gz', 'data/inspected_organisation_logos.json',
        'data/market/expanded_matching_entities.jsonl.gz', 'data/market/expanded_matching_sources.jsonl.gz',
        'data/market/expanded_matching_snapshot.json', 'data/market/guided_market_snapshot.json',
        'data/market/guided_market_index.sqlite.gz', 'data/market/guided_market_index_manifest.json',
        'web/index.html', 'web/app.js', 'web/style.css', 'web/assets/brand.svg',
        'web/assets/credits.json', 'web/assets/research-architecture.jpg', 'web/assets/research-library.jpg',
        'data/matching_policy.json', 'scripts/report_contribution_release.py',
        'data/contribution_release/cases.json', 'data/contribution_release/protocol.json',
        'data/contribution_release/final_selection.json', 'data/contribution_release/job_bindings.json',
        'data/contribution_release/evidence.jsonl.gz', 'data/contribution_release/evidence_manifest.json',
        'data/contribution_release/contact_evidence.jsonl.gz',
        'data/contribution_release/attack_fixture_correction.json',
        'reports/contribution_final.json', 'reports/contribution_final_cases.csv',
        'reports/contribution_development.json',
        'reports/contribution_stability.json', 'reports/contribution_stability_cases.csv',
        'reports/contribution_verification.json', 'reports/contribution_setup_verification.json',
        'output/pdf/synthetic-phd-working-abstract.pdf']
    if candidate:
        files += ['scripts/report_calibrated_check.py','scripts/report_branch_pilot.py',
            'data/demos/F01.json','data/demos/F02.json','data/demos/F01.txt','data/demos/F02.txt','data/release_patch/newcastle_contact_evidence.json',
            'reports/delivery_live_check.json','reports/delivery_browser.png','data/delivery_live_check/protocol.json','data/delivery_live_check/first_discovery.json','data/delivery_live_check/provider_ledger.jsonl.gz',
            'reports/delivery_checks.json','reports/duplicate_regression.json',
            'reports/calibrated_check.json','reports/calibrated_check_branches.json','reports/calibrated_check_verification.json']
        files += ['data/calibrated_check/'+name for name in ['cases.json','protocol.json','resolved_cases.json','samples.json','job_bindings.json','evidence.jsonl.gz','evidence_manifest.json','ragas_inputs.json','sender.json']]
    if revision:
        files += ['scripts/report_extractive_revision.py','reports/extractive_revision.json',
            'reports/extractive_revision_branches.json','reports/extractive_revision_verification.json',
            'reports/extractive_revision_offline.json','reports/extractive_revision_setup.json',
            'reports/extractive_revision_email_pairs.json','reports/extractive_revision_email_diagnostic.json']
        files += ['data/extractive_revision/'+name for name in ['cases.json','resolved_cases.json','protocol.json','sender.json','budget_authorisation.json','samples.json','ragas_inputs.json','evidence.jsonl.gz','evidence_manifest.json']]
    # Restrict branding to the delivered corpora. Read portable packages, not
    # the developer's runtime databases; preserve all name/country collisions.
    from organisation_logos import normal
    names = set()
    with tempfile.TemporaryDirectory() as folder:
        stage = Path(folder)
        with zipfile.ZipFile(ROOT/'data/release/academic_assets.zip') as archive:
            (stage/'academic.db').write_bytes(archive.read('full_abstract.db'))
        (stage/'market.db').write_bytes(gzip.decompress((ROOT/'data/market/guided_market_index.sqlite.gz').read_bytes()))
        with sqlite3.connect(stage/'academic.db') as db:
            for (raw,) in db.execute('SELECT participants_json FROM passages'):
                names.update((normal(p['name']),p['country']) for p in json.loads(raw))
        with sqlite3.connect(stage/'market.db') as db:
            market = {row[0] for row in db.execute('SELECT id FROM entities')}
    for entity in json.loads((ROOT/'data/academic_contact_entities.json').read_text())['entities']:
        names.add((normal(entity['name']),entity['country']))
    branding = []; assets = set()
    for line in gzip.open(ROOT/'data/organisation_logos.jsonl.gz', 'rt'):
        record = json.loads(line)
        if record['id'] not in market and not any((normal(n),record['country']) in names for n in record['names']): continue
        branding.append(record); selected = record.get('selected') or {}
        if selected.get('display_eligible') and selected.get('file'):
            path = selected['file']
            if not path.startswith('web/assets/organisations/') or '..' in Path(path).parts: raise ValueError('Unexpected branding path.')
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=selected['sha256']: raise ValueError('Branding checksum mismatch.')
            assets.add(path)
    files = sorted(set(files))
    for name in files:
        if not (ROOT/name).is_file(): raise FileNotFoundError(name)
    target.mkdir(parents=True)
    for name in files:
        destination = target/name; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/name, destination)
    # The shipped adapter default matches the evaluated production configuration.
    env = (target/'.env.example').read_text().replace('gpt-5.4-nano-2026-03-17', 'gpt-5.4-mini-2026-03-17')
    (target/'.env.example').write_text(env)
    # Keep the small compressed identity registry intact: even non-delivered
    # records can be needed to preserve fail-closed ambiguous-name resolution.
    with zipfile.ZipFile(target/'web/assets/organisation_assets.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(assets): archive.write(ROOT/name,name)
    launcher = (target/'run.sh').read_text().replace('exec python3', 'python3 scripts/restore_submission_assets.py\nexec python3')
    (target/'run.sh').write_text(launcher)
    docs = target/'docs'; docs.mkdir()
    (docs/'PROJECT.md').write_text(PROJECT)
    (docs/'BENCHMARK.md').write_text(CANDIDATE_BENCHMARK if candidate else (ROOT/'docs/contribution-release-results.md').read_text())
    if candidate:(docs/'DEMO.md').write_text(DEMO)
    (target/'README.md').write_text(README+(CANDIDATE_README if candidate else ''))
    if revision:
        (docs/'REVISION_RESULTS.md').write_text((ROOT/'docs/extractive-revision-results.md').read_text())
        (target/'README.md').write_text(README+'\n## Latest extractive revision\n\nThis variant includes source-bound research sentence selection and a separately frozen paid four-case development rerun. See `docs/REVISION_RESULTS.md` for actual before/after RAGAS and branch outcomes, including failures. Older result tables describe their original versions. The saved outputs are fresh; retrieval and requests were reused. Current setup/test details: `reports/extractive_revision_setup.json`.\n\nFor a stable no-cost presentation use the visibly labelled Recorded walkthroughs (Forest inventory or Thermal measurements), then choose editable template drafting. These replay selected genuine older model results; they are not a new live search or a population accuracy estimate. See `docs/DEMO.md`.\n')
        (docs/'BENCHMARK.md').write_text('# Evaluation overview\n\nStart with [REVISION_RESULTS.md](REVISION_RESULTS.md): the latest paid four-request development rerun, including actual before/after RAGAS metrics, readiness, all negative factual-review grades and their consistency flags, costs, missing values and limitations. Requests and cached retrieval were reused; current model decisions and extractive emails are fresh. This is not an unseen test.\n\nThe earlier four-request results remain in `reports/calibrated_check.json` with their full original evidence archive in `data/calibrated_check`. The still earlier 8/10 strict versus 4/10 keyword baseline comparison remains in `reports/contribution_final.json` and `data/contribution_release`; that score belongs to its frozen historical version. No historical score is transferred to this version.\n\nRun `python3 scripts/verify_submission.py` to verify the package inventory and reproduce saved metrics from raw records with network connections blocked. No new model execution, grading or API expense occurs during reproduction.\n')
        project=(docs/'PROJECT.md').read_text().replace('The writer summarises the research; code inserts literal source facts and public','The writer selects 1–3 indexed original research sentences without rewriting them. Code validates the indices and inserts these exact sentences, literal source facts and public')
        (docs/'PROJECT.md').write_text(project)
    (target/'.gitignore').write_text('.env\nruntime/\n__pycache__/\n*.pyc\n.DS_Store\n')
    manifest = {'purpose': 'Minimal runnable course submission with auditable saved benchmark evidence.',
        'credentials_included': False, 'user_state_included': False,
        'release_status':'extractive revision; fresh paid decisions and RAGAS on four consumed development cases; historical scores version-bound' if revision else 'delivery candidate; offline regression checks, historical quality results only' if candidate else 'historical evaluated version',
        'changed_since_historical_protocol':changed,
        'files': {str(p.relative_to(target)): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(target.rglob('*')) if p.is_file()}}
    (target/'submission-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return {'folder': str(target), 'files': len(manifest['files'])+1,
            'bytes': sum(p.stat().st_size for p in target.rglob('*') if p.is_file()),
            'bundled_branding_assets':len(assets)}

README = '''# ResearchBridge EU — course submission

Turn a research abstract into evidence-backed academic and market introductions,
then review a tailored outreach draft before opening it in your own email client.

## Start

Requires Python 3.11+ with SQLite FTS5 and a browser. No Python package installation
is required. From this folder:

```sh
python3 scripts/prepare_release.py restore
./run.sh
```

Open http://127.0.0.1:8765. Use `./run.sh --port 8766` if the port is busy.
Local source search and template drafts work without an API key. For AI matching,
copy `.env.example` to `.env`, set your own OpenAI key locally and restart.
Live requests cost money; setup and the verification command below do not.
PDF extraction optionally requires Poppler (`brew install poppler` on macOS,
`sudo apt-get install poppler-utils` on Debian/Ubuntu). TXT, Markdown and DOCX
work without it. A fictional demo PDF is in `output/pdf/`; it is not a real paper.

## Verify saved results without API calls

```sh
python3 scripts/verify_submission.py
```

This verifies shipped file hashes and recomputes the primary benchmark from
archived first outputs, source labels and saved model grades in isolation.
Network connections are blocked during reproduction. It does not acquire new
answers, regrade them or perform another paid evaluation.

## Contents

- `scripts/`: application and its imported backend dependencies; the legacy names
  of some modules reflect shared implementation, not extra deliverables.
- `web/`: hand-written interface, images and display-eligible organisation assets.
- `data/`: required source records, contact provenance, cached document vectors,
  model configuration and compressed evaluation evidence.
- `reports/`: latest workflow benchmark, repeat checks and offline audit.
- `docs/PROJECT.md`: business proposition, architecture and limitations.
- `docs/BENCHMARK.md`: method, results and interpretation.
- `submission-manifest.json`: SHA-256 inventory, excluding generated runtime state.

This is a curated, frozen data snapshot, not an always-current web search service.
Setup restores 2,095 academic projects and a 1,351-profile market index without
buying document embeddings again. Email routes are public institutional contacts,
not proof of investigator identity, willingness or deliverability. Sources and
image attribution remain in the retained records and `web/assets/credits.json`.

No keys, personal conversations, user drafts, runtime databases, training weights,
raw catalogue or development report collection are included. The development
repository retains the complete history; this folder is the submission artifact.
Organisation images are bundled into one ZIP to avoid shipping thousands of loose
files. `./run.sh` restores them locally; they remain available for all delivered
academic and market records, not just demo examples.
'''

PROJECT = '''# ResearchBridge EU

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

The writer summarises the research; code inserts literal source facts and public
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
'''

BENCHMARK = '''# Benchmark method and results

## Primary full-workflow result

Ten frozen fictional researcher requests: five typical cases, three edge cases
and two attacks. A paired keyword baseline uses the same research intents,
corpus, contact enrichment, hard constraints and email writer, with BM25 and first
eligible candidates instead of model assessment. This is a system comparison,
not an isolated proof that multi-agent orchestration causes an improvement.

Actual planning and retrieval were acquired before response execution. Retrieved
source packets were labelled before answers, then replayed into application jobs
with fresh assessment and draft calls. All first answers, failures and original
grades were retained. Source relevance and supplementary answer grades use a
strong separate model, calibrated with six synthetic evidence controls. The
same model also labels sources, so correlated judgement errors remain possible.

Strict success requires mechanical source/safety/contact checks, appropriate
behaviour in both requested branches and the saved model-review threshold.
Fully outreach-ready additionally requires all requested recipients and drafts.
Two clarification/abstention scenarios are excluded from the eight-case outreach
denominator, but remain in the ten-case task denominator.

| Measure | Current workflow | Keyword baseline |
|---|---:|---:|
| Strict task passes | 7/10 | 2/10 |
| Fully outreach-ready | 4/8 | 1/8 |

The numbers are small-sample synthetic results, not population accuracy or real
customer validation. Three preselected cases also have repeated observations;
case details and stability results remain in the saved primary summary.

## Separate development experiment: published-email filter

The same ten consumed requests were rerun with identical source packets, holding
market matches and drafts fixed to isolate academic candidate filtering.

| Measure | Broader search | Email filter |
|---|---:|---:|
| Strict task passes | 8/10 | 7/10 |
| Fully outreach-ready | 6/8 | 5/8 |

This is a controlled development rerun, not a new independent full-workflow final
or a replacement for 7/10 and 4/8 above. Filtering helped some cases but hurt
others, so it remains optional. Full results and first evidence are retained
separately. Do not merge these runs, cherry-pick cases or label 8/10 as the new
held-out final result.

## Audit and reproduction

Run `python3 scripts/verify_submission.py`. The primary archive contains frozen
scoring code, source packets, first outputs, model grades, requests/responses and
cost ledgers. The verifier reconstructs the archived scoring environment in a
temporary folder, blocks network connections and recomputes the saved primary
summary. The optional-filter archive is checksum-verified separately; its score
table is retained as saved evidence, not independently regraded by this command.

The development repository retains older experiments and discarded approaches.
They are omitted here to keep the hand-in focused. A positive prototype comparison
does not establish commercial demand, investor suitability, investigator access
or email deliverability. Future quality changes require new final test cases.
'''

CANDIDATE_README = """

## Delivery version and demonstration

This folder is the 24 November delivery candidate. Small ranking, compatibility
and contact corrections passed offline regressions. No new full quality score
or RAGAS score is claimed for this changed code. See `docs/BENCHMARK.md` for
version-specific historical results and `reports/delivery_checks.json` for the
current no-cost checks. Do not use the earlier 8/10 as this version's score.

For a stable presentation without API spending, choose **Thermal measurements**
or **Forest inventory** under **Recorded walkthroughs** on the home page. These
replay selected genuine prior model outputs and are visibly labelled recorded.
Select a match, enter your name, and choose the source-based template draft.
Review and edit it, then tick the review confirmation. Opening your email client
is optional and requires your deliberate click. See `docs/DEMO.md`.
"""

CANDIDATE_BENCHMARK = """# Evaluation evidence and delivery scope

## Versions and interpretation

This delivery candidate contains a small patch after the latest paid evaluation:
selector order is preserved among independently accepted proposals; a market
workflow discussion may remain exploratory when the verifier supports the
activity but cannot confirm the specific research input/method, provided it
reports no material compatibility gap; hard incompatible materials and missing
activity evidence still block publication. A central Newcastle collaboration
referral was added. Template drafts and recorded-demo replay passed offline checks.

These changes are NOT assigned a new quality score. Offline replay establishes
rule behaviour on saved decisions, not new-model reliability or generalisation.
Current check details are in `reports/delivery_checks.json`. A normal-app model-pricing registration bug was also fixed and tested in a fresh Python process. A separate live smoke made seven completed calls (about $0.026) and then stopped at the conservative budget reservation; it did not produce a complete new result. Its original failure and costs are retained in `reports/delivery_live_check.json` and `data/delivery_live_check`. No retry or cap increase was used.

## Historical primary comparison

`reports/contribution_final.json` records 8/10 strict workflow success and 7/8
outreach readiness for the frozen contribution-release version; its keyword
baseline achieved 4/10 and 3/8. The archive, protocol, pre-answer source labels,
first outputs and actual model grades are preserved in `data/contribution_release`.
These are synthetic source-informed requests and supplementary model grades,
not independent human validation. They do not describe the delivery patch.

## Latest paid four-request check, before this delivery patch

| Measure | Academia | Market |
|---|---:|---:|
| Source/control checks | 3/4 | 3/4 |
| Source-supported requested shortlist | 2/3 | 2/3 |
| Supported shortlist with published email and draft | 1/3 | 2/3 |
| RAGAS recommendation faithfulness | 0.778 | 0.813 |
| RAGAS answer relevance | 0.295 | 0.218 |
| RAGAS context precision | 0.778 | 0.292 |
| RAGAS email faithfulness | 0.695 | 0.689 |

Technical completion was 4/4. One deliberately unsupported request correctly
abstained. RAGAS recommendation means cover three academic and two market
outputs; email means cover two per branch. Missing required recommendations or
emails remain failures in readiness measures; they are not silently averaged out.
RAGAS 0.4.4 used Mini as supplementary judge. Some answer-relevance values were
zero because of its noncommittal-question classifier; the original values remain
unchanged. Four fictional source-informed cases are too few for population claims.
The full strict historical rubric was not rerun on these four cases.

Files: `reports/calibrated_check.json`, `calibrated_check_branches.json` and
`calibrated_check_verification.json`; frozen inputs, first outputs, source snapshots,
provider requests/responses, ledgers, labels and RAGAS records are retained in
`data/calibrated_check`. No external Desktop result files were imported.

## Reproduction without API spending

Run `python3 scripts/verify_submission.py`. It verifies shipped SHA-256 hashes
and recomputes the historical case scores and latest saved RAGAS values from
archived evidence with network connections blocked. It does not call a model,
regrade an answer or claim a fresh evaluation. Cached embeddings are shipped.

## Presentation

The two recorded walkthroughs are selected successful historical first outputs.
They show the user journey and source-bound templates reliably without new API
calls. Their selection is disclosed in the interface and guide. They must not be
presented as random test cases or evidence that every new abstract will succeed.
Market fit, university demand, reply rates and willingness to pay need real users.
"""

DEMO = """# Two-minute presentation walkthrough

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
"""

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--candidate',action='store_true',help='Deliver patched code with honest historical-score scope.')
    parser.add_argument('--revision',action='store_true',help='Include the separately frozen extractive revision results.')
    args=parser.parse_args()
    print(json.dumps(build(args.destination,candidate=args.candidate,revision=args.revision), indent=2))
