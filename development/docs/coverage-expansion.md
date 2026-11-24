# Coverage expansion: separate experiment

## Current status — completed expansion experiment

The optional **expanded profile is now implemented and indexed**: 2,095 projects, using one full-abstract vector per project, and 25 industry evidence notes across five bounded themes. Run `python3 scripts/web_app.py --profile expanded`; the default remains the evaluated V4 baseline. The expanded variant does not inherit V4 quality scores. All **205 tests pass**. See [embedding comparison and expanded integration results](embedding-strategy-results.md).

On 32 fresh synthetic known-project recovery queries, full abstracts and sliding windows both recovered 29/32 target projects in the top five; BM25 recovered 32/32. Full abstracts use 2,095 rather than 3,965 vectors. The optional query adapter remains disabled: it did not improve validation. The full expansion experiment cost $0.08157014; browser QA uses a separate ledger. Human content grades and teammate reproduction remain open.

The original preparation/protocol notes below are retained as history; their pending-work statements describe that earlier stage.

## Latest prepared variant: ENGAGE.EU

An additional, isolated variant includes all eligible direct-entity ENGAGE.EU projects: **2,095 projects / 3,965 passages**, including 104 unique alliance projects. It preserves the original 2,000-project sample. See [membership, counts and build command](engage-university-coverage.md). New indexing should use this variant explicitly; it is not yet embedded or active. The sections below describe the original 2,000-project preparation and its unchanged sector plan.

## Original preparation boundary

V4 development/final evaluation and the local interface are complete. This expansion is **not part of those scores**. The first preparation step has selected **2,000 projects / 3,779 exact-source passages** from the existing catalogue, separately from V4's 250 projects / 477 passages. These are prepared text/FTS records: **new embeddings, expanded industry-agent integration and expanded quality evaluation are not yet complete**. The default app continues to use V4.

The prepared set includes 943 distinct HES institution-name/country pairs across 41 retained country codes. HES includes similar education bodies; these are not verified university identities, active laboratories, interested collaborators or available resources. The count does not add new upstream projects to the existing 82,813-record catalogue; it expands the subset prepared for semantic indexing.

## Why these options

We propose a finite set of fifteen research-to-industry themes. The organising justification is the European Commission's [Horizon Europe structure](https://research-and-innovation.ec.europa.eu/funding/funding-opportunities/funding-programmes-and-open-calls/horizon-europe_en), which links research collaboration to societal challenges and industrial competitiveness through six clusters. Our theme names, mapping and use cases below are design choices, not an official market taxonomy, evidence of paying demand or endorsement.

Cluster key: 1 health; 2 culture/creativity/inclusive society; 3 civil security; 4 digital/industry/space; 5 climate/energy/mobility; 6 food/bioeconomy/natural resources/agriculture/environment. Cross-cutting themes can map to more than one cluster; the table gives an indicative primary home.

| Proposed theme | Cluster | Research-to-industry investigation | Theme-selected projects |
|---|---:|---|---:|
| Heat pumps and efficient buildings | 5 | Can a research method reduce diagnostic or maintenance uncertainty? | 37 |
| Forest inventory and ecosystem monitoring | 6 | Does the research address field data, annotation or inventory workflow constraints? | 100 |
| Batteries and energy storage | 5 | Does the method address storage operation, degradation or integration? | 100 |
| Circular materials and recycling | 4 | Can research improve separation, recovery or material characterisation? | 100 |
| Manufacturing and robotics | 4 | Can a method address deployment, inspection or robot integration? | 100 |
| Diagnostic research and medical imaging | 1 | Is there a research collaboration on imaging, measurement or diagnostic methods? | 100 |
| Biotechnology and bioprocessing | 6 | Can research address process monitoring, reproducibility or scale-up? | 96 |
| Agriculture and food systems | 6 | Can research support crop observation, resource efficiency or food systems? | 81 |
| Water treatment and management | 6 | Can research improve sensing, treatment or operational monitoring? | 100 |
| Climate adaptation and risk modelling | 5 | Can methods improve exposure, flood modelling or resilience planning? | 100 |
| Sustainable mobility and transport | 5 | Can research support transport efficiency, maintenance or electrification? | 81 |
| Cybersecurity and civil resilience | 3 | Can research support vulnerability assessment or civil cyber resilience? | 100 |
| Digital infrastructure and computing | 4 | Can research improve cloud/edge reliability, efficiency or interoperability? | 95 |
| Space and Earth observation | 4 | Can satellite/remote-sensing methods address a documented downstream workflow? | 100 |
| Cultural heritage and digital humanities | 2 | Can research improve archival access, document processing or conservation? | 100 |

Counts are selection-rule matches, not human relevance labels. Projects can overlap between themes. Quotas are capped at 100 per theme and are not guaranteed: narrow phrases and the date/participation filter left fewer matches in some themes. A seeded background sample fills the unique total to 2,000. Do not broaden claims to fill a numeric target. Existing industry evidence still covers only heat-pump servicing and forest inventory; academic text for a theme does not establish its industry coverage.

For a limited course deadline, add industry themes in batches that test different constraints: energy/storage and manufacturing for deployment/integration; circular materials and water for resource workflows; then health/biotech and other themes only after evidence coverage is reviewed. The fifteen-theme map lets us expand coherently without presenting fifteen shallow sector labels as fifteen working services.

## Prepared academic data

`scripts/prepare_expanded_corpus.py` uses only local retained data and makes no API requests. It selects scheduled SIGNED projects with nonempty objectives and a non-ended HES participation as of 18 November 2026. Within each theme, phrase matches are ranked and countries are visited round-robin; a fixed-seed background sample fills the remaining slots. The deterministic country bucket is the first sorted participant country; this reduces one simple concentration pattern but is not representative sampling or an institution-balance guarantee.

Original descriptions are chunked with the existing 220-word/35-word-overlap routine. Text offsets, hashes, source URLs, dates and academic participations are preserved. No original benchmark questions or labels drive selection. Existing V4 sources and indices are untouched. New evaluation splits must exclude reused old benchmark targets as well as prompts; the preparer itself does not read those case files.

Files:

- `data/expanded/sectors.json`: proposed themes, search phrases, cluster mapping and fixed selection settings.
- `data/expanded/academic_manifest.json`: selected IDs, objective hashes, reasons and corpus fingerprint.
- `runtime/expanded/rag_pilot.db`: local ignored passage/FTS database. Another machine must rebuild it.

Rebuild into separate paths:

```sh
python3 scripts/prepare_expanded_corpus.py
```

The command rejects baseline database destinations. The source catalogue is opened read-only. Prepared text is **not** evidence that a researcher is accepting collaborators or that resources are accessible.

## Next implementation gates

1. **Academic indexing:** cache embeddings for the new passages in a separate database, reusing identical content embeddings where possible. Predeclare and enforce a small paid-call ceiling; report actual token usage. Do not overwrite V4's cache.
2. **Industry evidence:** for each added working theme, collect multiple primary sources spanning a documented problem, existing solution, adoption constraint and organisation. Retain dates, source URLs, attributed paraphrases and hashes. A supplier's product claim is self-report, not independent performance or willingness-to-pay evidence. If this evidence is absent, the agent must report a gap. Review entity locations and public contact routes separately; do not infer email addresses.
3. **Explicit expanded profile:** integrate new theme enums/retrieval assets in a separately identified configuration. Verify citation canonicalisation, recipient provenance and approval freshness still hold. Show which profile and coverage are active in the interface. Keep baseline mode available.
4. **Fresh evaluation:** predeclare new development and final cases with positive matches, distractors, complementary vocabulary and no-answer cases across themes. Original six final cases are consumed; do not use them to select changes. Broader retrieval is an experiment, not an automatic improvement.
5. **Embedding experiment:** compare BM25, frozen provider embeddings and a lightweight learned query adapter on the same expanded passages. Use project-disjoint training/validation/test splits; no training or settings selection on final cases. Keep the previous synthetic adapter result (only 1/40 improved ranks) as an earlier negative/limited result. A query adapter does not fine-tune OpenAI's encoder weights. Use validation only to choose regularisation; evaluate the fresh test once and retain negative results. Add human cross-vocabulary labels before making a semantic generalisation claim.
6. **End-to-end comparison:** evaluate grounded recommendations, source fit, gap handling, selected verification and reviewed outreach, together with calls/cost. Retrieval metrics alone do not establish business value. Human stakeholder feedback remains necessary for actual market validation.

These gates are planned beyond the completed preparation step. No expanded performance or fine-tuning benefit is claimed.

## Preparation checks

All 185 tests pass, including three new checks for repeatable selection/source offsets and hashes, exclusion of ineligible projects, and refusal to overwrite the source or baseline databases. The prepared SQLite integrity check returned `ok`. The 36 algorithm source hashes in the V4 release freeze still match. These checks establish preparation integrity, not semantic relevance or expanded recommendation quality.
