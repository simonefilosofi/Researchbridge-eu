# ENGAGE.EU university coverage

## Current status — completed expansion experiment

The optional **expanded profile is now implemented and indexed**: 2,095 projects, using one full-abstract vector per project, and 25 industry evidence notes across five bounded themes. Run `python3 scripts/web_app.py --profile expanded`; the default remains the evaluated V4 baseline. The expanded variant does not inherit V4 quality scores. All **205 tests pass**. See [embedding comparison and expanded integration results](embedding-strategy-results.md).

On 32 fresh synthetic known-project recovery queries, full abstracts and sliding windows both recovered 29/32 target projects in the top five; BM25 recovered 32/32. Full abstracts use 2,095 rather than 3,965 vectors. The optional query adapter remains disabled: it did not improve validation. The full expansion experiment cost $0.08157014; browser QA uses a separate ledger. Human content grades and teammate reproduction remain open.

The original preparation/protocol notes below are retained as history; their pending-work statements describe that earlier stage.

Checked 18 November 2026. All ten institutions listed on the official [ENGAGE.EU partner page](https://www.engageuniversity.eu/partners/) have project records in the retained catalogue. St.Gallen is explicitly recorded as the associated higher-education partner listed separately by the alliance, rather than silently treating every institution's status as identical.

The existing thematic/background sample underrepresented this alliance: some universities had no selected project. We now add **every eligible project with a direct mapped ENGAGE.EU institution participation**, independently of theme quotas. This preserves all original 2,000 project IDs and adds **95 unique projects**, for **2,095 projects and 3,965 source passages**. The cohort contains **104 distinct eligible ENGAGE.EU projects**; university counts overlap where institutions participate in the same project.

| University | Country | Catalogue projects, all dates | Eligible ongoing projects included |
|---|---|---:|---:|
| University of Mannheim | DE | 48 | 8 |
| Luiss University | IT | 43 | 13 |
| NHH Norwegian School of Economics | NO | 17 | 5 |
| Tilburg University | NL | 150 | 44 |
| University of National and World Economy | BG | 13 | 1 |
| University of Toulouse Capitole | FR | 22 | 4 |
| WU Vienna University of Economics and Business | AT | 73 | 10 |
| Hanken School of Economics | FI | 11 | 3 |
| Ramon Llull University | ES | 7 | 3 |
| University of St.Gallen | CH | 49 | 14 |

## Definitions and limits

Counts are computed from our retained CORDIS catalogue built 16 November 2026, not an exhaustive search of each university's research portal. Eligible means scheduled start <= 18 November 2026 <= scheduled end, SIGNED status, nonempty objective and a non-ended HES participation by that exact institution. This does not verify actual activity, resources, staff affiliations or willingness to collaborate. Historical project counts remain separately reported and are not relabelled as current opportunities.

The registry uses exact CORDIS organisation IDs, source names and countries; conflicting identity data fails rather than merging approximately similar names. For example, University of Mannheim is not the similarly named university of applied sciences. Toulouse Capitole's current and historical organisation entries are both explicit. The university's [history page](https://www.ut-capitole.fr/home/the-university/the-university-history) explains its 2023 institutional change. The original source identities remain distinct; no global canonical-ID merge is performed.

Separately registered constituent institutions, research foundations and affiliated hospitals are not automatically attributed to the parent university. That matters for federated universities such as Ramon Llull and Toulouse Capitole: the counts here are deliberately direct-entity coverage and may omit related units. Membership is sourced from the alliance; CORDIS identity mappings are explicit reviewed source matches, not an assertion that the alliance publishes those IDs.

Academic projects can cover economics, law, management and social sciences even though the original industry pilot covers only heat-pump servicing and forest inventory. Inclusion does not create industry evidence or a validated application in those subjects. Future enrichment should include organisational innovation, governance, entrepreneurship and social-impact evidence when sources support it, rather than force business-school work into technical sector labels.

## Files and reproduction

- `data/expanded/engage_universities.json`: membership status, exact CORDIS entities, country and source provenance.
- `data/expanded/academic_manifest_engage.json`: selected projects and content hashes, including per-university coverage and project IDs.
- `reports/engage_coverage.json`: directly inspectable coverage counts and gaps.
- `runtime/expanded/rag_pilot_engage.db`: ignored, isolated passage/FTS database; needs regeneration on another machine.

```sh
python3 scripts/prepare_expanded_corpus.py \
  --institutions data/expanded/engage_universities.json \
  --db runtime/expanded/rag_pilot_engage.db \
  --manifest data/expanded/academic_manifest_engage.json
```

The original expanded dataset and the frozen V4 backend/evidence remain untouched. The new corpus is **prepared but not yet embedded or connected to the application**. The interface still uses V4's 250-project semantic corpus. New embedding and integration work must target the ENGAGE-inclusive files explicitly, followed by fresh evaluation. No new paid API calls, commits or real messages were made for this expansion.

Tests cover exact-ID inclusion, rejection of name/country conflicts, exclusion of ended participations/historical projects, and honest reporting of a missing eligible cohort. Counts establish retained-source coverage, not recommendation quality.
