# Market contact and description research

## Latest full remaining-name research pass — 18 November 2026

All 15,016 records outside the existing 40 inspected profiles received a named web-search attempt; 1,256 temporary search failures were retried. Consolidation now yields description leads for 5,705 candidate records and public email leads for 5,017. This includes unreviewed website matches; inspected coverage remains 40 profiles. Public emails remain unestablished for 10,039 records and descriptions for 9,351, with every gap retained. All candidates keep the source-listed current-project portal form fallback. No guessed emails, automatic approvals, new embeddings, production RAG integration or real sending were added. See [method, final counts, full queue and limitations](market-contact-research-v2.md).


Research completed on 18 November 2026. The full 15,056-candidate pool remains linked to qualifying academic projects in the retained snapshot. This pass expands website evidence; it does not confirm live project activity or complete every market profile.

## Results and counting units

| Evidence | Candidate records covered |
|---|---:|
| Description evidence from website extraction or inspected profiles | 1,120 |
| At least one public email candidate from either layer | 683 |
| Both description and public email evidence | 669 |
| Individually inspected profiles with explicit gaps | 40 |
| Inspected profiles with a role-labelled email | 39 |

The inspected set contains 41 email routes and one official-form route. It grew from four to 40 profiles. Combined coverage is a union, not the sum of the automatic and inspected counts. There are 2,589 distinct extracted/public email strings across the combined evidence; this is not a count of suitable or verified recipients.

The automated pass planned and attempted 4,585 page requests: 1,952 HTTPS-first source URLs plus two bounded follow-up batches of same-host redirects and contact/about pages. It retained 3,042 usable HTML pages associated with 1,192 candidate records. HTTP failures, redirects, timeouts, access denials and missing metadata remain recorded. A separate targeted search retrieved six official pages, including F6S's legal PIC identification and specialist collaboration routes.

Most of the broad layer is unreviewed. Descriptions are labelled as website meta descriptions or visible paragraphs; company identity, relevance and source quality still need checking. No extracted address becomes an approved recipient automatically. Press, recruitment, privacy and other clearly unsuitable addresses/pages are excluded conservatively, but the filter cannot establish that every remaining address is suitable. General office, product sales, research collaboration and proposal collaboration are different routes. Deliverability is untested for every address.

## Inspected examples

- SYNYO publishes distinct proposal-collaboration and cooperation addresses on its official contact page.
- F6S Innovation publishes an EU-project collaboration route; its about page explicitly identifies the Irish for-profit entity and PIC, separately from its nonprofit.
- Arbonaut's ProMS page publishes a platform-specific enquiry address. It is not a universal contact for every Arbonaut activity.
- Deep Blue distinguishes its research/EU-project contact from consulting.
- TTTech's headquarters route is distinguished from its subsidiary addresses.
- META Group has an official form fallback; no suitable public email was established in this pass.

All 40 inspected profiles retain source URLs, observation times, short evidence fragments, archived HTML hashes, contact purposes and unresolved identity/remit/portfolio checks. They are not all independently verified legal entities or fully recommendation-ready investor profiles. Do not infer that a group website describes every subsidiary's services. The original portfolio evidence remains one typed InnoEnergy/ecop example; this contact pass did not expand investment portfolios or mandates.

## What remains

The queue covers every candidate, including failures and untouched records:

| Queue state | Records |
|---|---:|
| Official website discovery not yet performed | 13,037 |
| Source-listed website could not be resolved to a usable HTML observation | 822 |
| Website observations retained, awaiting individual review | 1,157 |
| Official-source profile inspected, with explicit gaps | 40 |

A record in the first row has not received a targeted name/country website search. It is not evidence that no website or public email exists. Across the union, 13,936 records still have no description evidence and 14,373 have no public email evidence. It is therefore incorrect to call email/description collection complete. All candidates retain source-listed current-project portal forms as a fallback; portal delivery and login requirements have not been tested.

Next research should prioritise relevance to the supported themes and spread academic coverage, while preserving the whole queue. Resolve identity first, inspect official descriptions and the contact purpose, and collect investment mandates/portfolio or customer examples separately. The earlier target of at least 200 reviewed market profiles remains open. Avoid growing a purported investor database merely by calling every CORDIS private participant an investor.

## Files

- `data/market/reviewed_entity_profiles.json`: 40 inspected profiles and 53 archived-source references.
- `data/market/enrichment_queue.jsonl.gz`: one status record for each of the 15,056 candidates; IDs, names, countries, current project counts, source websites, evidence availability and gaps.
- `runtime/market_profiles.db`: rebuilt market snapshot with the 40 profiles, full research objectives, role-labelled contacts and typed FTS passages.
- `runtime/market_web_evidence.db`: separate unreviewed website observations, keyed by candidate and URL.
- `runtime/market_research/bulk/`: retained job lists, curl metadata and HTML archives; `targeted/` holds the additional searched pages. Runtime files are ignored by Git.
- `reports/market_web_collection.json`: automated-pass counts and response outcomes.
- `reports/market_contact_description_coverage.json`: combined coverage and outstanding work.
- `data/market/web_collection_snapshot.json` and `profile_enrichment_snapshot.json`: input/output, registry and queue hashes.

The retained website archives occupy about 581 MB for the bulk pass. The durable curated registry, compressed queue and reports are separate from the ignored archives and SQLite snapshots. No production-agent integration, new dense embeddings, model API requests, automatic sending or scheduled crawling was added.

## Reproduce / resume

The standard-library script plans, fetches, follows and compiles. It invokes the system curl executable for network access, with verified TLS, HTTP(S) only, no automatic redirect following, a 9-second request timeout and a 1.5 MB response limit. Follow-up planning permits only the original host or its www variant. Cross-host moves require separate source/identity research. The fixed run used only two follow-up batches; the script does not automatically crawl indefinitely.

```sh
# Inspect the stored jobs before downloading. Existing response metadata is skipped.
python3 scripts/collect_market_web_evidence.py fetch --jobs runtime/market_research/bulk/jobs_all.json --output runtime/market_research/bulk/unused.json
# Compile to a new file; existing output databases are refused.
python3 scripts/collect_market_web_evidence.py compile --jobs runtime/market_research/bulk/jobs_all.json --output runtime/market_web_next.db --report reports/market_web_next.json
python3 -m unittest tests.test_market_web_evidence
```

The broader deployment environment may need network access. In this session downloads used direct tool-mediated curl calls with the same bounds because execution permissions differ from an ordinary Terminal. No persistent job was left running.

Verification: all 240 offline tests pass. Tests cover extraction status/provenance, unsuitable pages and addresses, placeholder descriptions, unsafe URL rejection, same-host redirects without body files, bounded resumable fetching, and refusal to overwrite snapshots. Fifty-three inspected source archives and the final database hashes were checked. Existing evaluated V4 code remains unchanged. Coverage is a data-collection measure, not a model-quality score.
