# Catalogue-wide academic–market discovery

Snapshot: 18 November 2026, built from the retained CORDIS catalogue dated 16 November. This extends discovery to all retained academic institutions, including research institutes, beyond ENGAGE.EU. The existing university-page discovery remains separate.

## Coverage

- 7,595 academic source identity records, representing 7,711 source name/country pairs. Same-ID aliases are retained. These are not independently verified unique universities.
- 4,312 academic records have scheduled projects; 3,856 have private-sector co-participants.
- 15,056 private-sector source candidates, across 5,548 shared projects.
- 247,895 project-level links, or 219,610 distinct academic/private pairs.
- Within the existing expanded semantic corpus: 1,009 matching academic source records, of which 941 have private co-participants. The corpus's 984 name/country pairs use a different counting unit: a name may have multiple source IDs.
- The separate ROR inventory has 5,887 education records. It overlaps this directory and must not be added to its totals.

Historical-only academics remain searchable with zero scheduled links. HES, REC and PRC are source classifications. Records include source IDs, names/aliases and countries. Each link retains project title, URL, dates, source update timestamp, and both participants' roles and ended flags. ROR candidates remain unverified.

## Meaning and limits

A link means CORDIS lists the entities on the same project. Projects must be SIGNED, have nonempty objectives and scheduled dates containing the snapshot date; participations must not be marked ended. This is evidence of consortium co-participation, not proof of a bilateral agreement, current work, available resources, willingness to collaborate, investor mandate or a suitable contact.

No company profile, email or investment remit is inferred from co-participation. None of these candidates yet counts toward the target of 200 recommendation-ready market profiles. Existing 149 university-page relationship leads retain their original typed scopes; overlapping organisations are not counted as new unique reviewed profiles.

The directory covers the retained European CORDIS data, not every European university, laboratory or private partner. Academics without suitable project evidence need official university/TTO/lab sources. Research institutes outside the current semantic corpus are discoverable here but have not been newly embedded or integrated into agent recommendations.

## Reproduce and inspect

```sh
python3 scripts/build_market_coparticipation.py build --db runtime/market_catalogue.db --report reports/market_coparticipation_coverage.json
python3 scripts/build_market_coparticipation.py find --name BOLOGNA --limit 3
python3 scripts/build_market_coparticipation.py partners --academic-id cordis:999993953:IT --limit 3
```

The builder refuses existing output databases; use a new target for refreshes, verify it, then replace the active file. Source databases are opened read-only. This is a reproducible manual snapshot, not an installed automatic refresh job. Shared-project count is an inspection order, not a topic-fit ranking.

Coverage and examples are saved in `reports/market_coparticipation_coverage.json` and `reports/market_coparticipation_examples.json`; input/output hashes are in `data/market/catalogue_coparticipation_snapshot.json`. Runtime SQLite is ignored by Git and can be rebuilt from the retained catalogue and corpus.

## Next collection step

Prioritise candidates relevant to the five supported themes, spread across the wider academic directory rather than only ENGAGE.EU. Inspect official organisation and academic-unit pages for identity, relationship scope, topic/purpose, operating or investment remit, dates and public professional contact routes. Add formal agreements only where explicitly evidenced. Keep discovered, partially reviewed and recommendation-ready states separate before market retrieval and ranking are enabled. No interface changes, new embeddings, model calls or real sending are part of this data build.
