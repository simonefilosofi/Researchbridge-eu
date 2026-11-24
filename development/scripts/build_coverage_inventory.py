"""Build research inventories from retained official bulk archives (standard library only)."""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import json
import re
import unicodedata
import zipfile

ROOT = Path(__file__).resolve().parent.parent / 'data'
RAW = ROOT / 'raw'
OUT = ROOT / 'processed'
EU27 = set('AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE'.split())
REVIEW = set('AM AZ GE KZ TR'.split())


def norm(value):
    value = unicodedata.normalize('NFKD', value).casefold()
    return re.sub(r'[^\w]+', ' ', ''.join(c for c in value if not unicodedata.combining(c))).strip()

def build_inventory(raw_dir=RAW, output_dir=OUT, ror_archive='ror-v2.15.zip',
                    ror_release='10.5281/zenodo.23500708',
                    expected_md5='5522990688eb1b94811a8145e131b41e', research_date=None):
    import datetime as dt
    RAW, OUT = Path(raw_dir), Path(output_dir)
    OUT.mkdir(parents=True, exist_ok=True)
    research_date = research_date or dt.date.today().isoformat()
    dt.date.fromisoformat(research_date)

    def dump(name, obj):
        (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')

    def write_lines(name, rows):
        with gzip.open(OUT / name, 'wt', encoding='utf-8') as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')

    ror_path = RAW / ror_archive
    if expected_md5 and hashlib.md5(ror_path.read_bytes()).hexdigest() != expected_md5:
        raise ValueError('ROR checksum mismatch')
    with zipfile.ZipFile(ror_path) as z:
        ror = json.loads(z.read(next(n for n in z.namelist() if n.endswith('.json'))))

    institutions, education, review = [], [], []
    country_names = {}
    name_index = defaultdict(set)
    for item in ror:
        if item['status'] != 'active':
            continue
        locations = [x['geonames_details'] for x in item['locations']]
        europe = [x for x in locations if x.get('continent_code') == 'EU' or x.get('country_code') in EU27]
        broader = [x for x in locations if x.get('country_code') in REVIEW]
        if not europe and not broader:
            continue
        row = {
            'ror_id': item['id'],
            'name': next(n['value'] for n in item['names'] if 'ror_display' in n['types']),
            'names': item['names'], 'types': item['types'],
            'locations': locations, 'domains': item['domains'],
            'website': next((x['value'] for x in item['links'] if x['type'] == 'website'), None),
            'relationships': item['relationships'],
            'coverage_level': 'institution_identity_only',
            'source_release': ror_release,
            'scope': 'europe_or_eu27' if europe else 'extended_geography_review',
        }
        if not europe:
            review.append(row)
            continue
        institutions.append(row)
        for location in europe:
            country_names[location['country_code']] = location['country_name']
        if 'education' in item['types']:
            education.append(row)
            for name in item['names']:
                if set(name['types']) == {'acronym'}:
                    continue
                for loc in europe:
                    name_index[(loc['country_code'], norm(name['value']))].add(item['id'])

    scope_countries = set(country_names) | EU27
    write_lines('europe_research_organisations.jsonl.gz', institutions)
    write_lines('europe_education_institutions.jsonl.gz', education)
    write_lines('extended_geography_review.jsonl.gz', review)
    by_country = Counter()
    for row in education:
        for code in {x['country_code'] for x in row['locations'] if x['country_code'] in scope_countries}:
            by_country[code] += 1

    stats = {
        'research_date': research_date,
        'scope_policy': 'Active ROR records with any location tagged continent EU (Europe, not EU membership), or in an EU27 country. AM/AZ/GE/KZ/TR outside that rule retained in a separate review inventory. CORDIS uses the resulting country set; country-level matching is less precise than location-level matching.',
        'ror': {
            'release': ror_release, 'global_source_records': len(ror),
            'active_europe_research_organisations': len(institutions),
            'active_europe_education_institutions': len(education),
            'education_country_or_territory_count': len(by_country),
            'education_by_country': dict(sorted(by_country.items())),
            'extended_review_organisations': len(review),
            'warning': 'Education type includes universities and similar organisations. These are identity records, not individually verified universities or evidenced collaboration capabilities.',
        }, 'programmes': {},
    }
    all_project_ids = set()
    all_higher_education_project_ids = set()
    all_hes_ids = set()
    for programme, archive_name in [('horizon_europe', 'cordis-horizon.zip'), ('horizon_2020', 'cordis-h2020.zip'), ('fp7', 'cordis-fp7.zip')]:
        archive = RAW / archive_name
        if not archive.exists():
            stats['programmes'][programme] = {'status': 'not_downloaded'}
            continue
        with zipfile.ZipFile(archive) as z:
            def rows(basename):
                name = next(n for n in z.namelist() if Path(n).name.casefold() == basename)
                # These exports contain malformed quote escaping in free-text fields.
                # Their quoted field-boundary delimiter remains consistent. Preserve
                # embedded newlines and fail closed on any unexpected column count.
                text = z.read(name).decode('utf-8-sig')
                header, body = text.split('\n', 1)
                columns = next(csv.reader([header], delimiter=';'))
                starts = [m.start() for m in re.finditer(r'(?m)^"\d+";"', body)]
                if not starts or body[:starts[0]].strip():
                    raise ValueError('Unrecognised or empty CORDIS record prefix')
                for start, end in zip(starts, starts[1:] + [len(body)]):
                    record = body[start:end].rstrip('\r\n')
                    if not record.startswith('"') or not record.endswith('"'):
                        raise ValueError('Malformed CORDIS record boundary')
                    values = record[1:-1].split('";"')
                    if len(values) != len(columns):
                        raise ValueError('Unexpected CORDIS column count: '+basename)
                    yield dict(zip(columns, (value.replace('""', '"') for value in values)))
            org_rows = list(rows('organization.csv'))
            for org in org_rows:
                org['source_country_code'] = org.get('country')
                org['country'] = {'UK': 'GB', 'EL': 'GR'}.get(org.get('country'), org.get('country'))
            european = [r for r in org_rows if r.get('country') in scope_countries]
            extended = [r for r in org_rows if r.get('country') in REVIEW and r.get('country') not in scope_countries]
            hes_rows = [r for r in european if r.get('activityType') == 'HES']
            hes_by_project = defaultdict(list)
            for row in hes_rows:
                hes_by_project[row['projectID']].append(row)
                if row.get('organisationID'):
                    all_hes_ids.add(row['organisationID'])
            project_ids = {r['projectID'] for r in european}
            links = []
            matches = 0
            for r in european:
                ids = name_index.get((r['country'], norm(r['name'])), set()) if r.get('activityType') == 'HES' else set()
                match = next(iter(ids)) if len(ids) == 1 else None
                matches += bool(match)
                links.append({
                    'project_id': r['projectID'], 'programme': programme,
                    'organisation_id': r.get('organisationID'), 'name': r['name'],
                    'country': r['country'], 'source_country_code': r['source_country_code'], 'activity_type': r.get('activityType'),
                    'role': r.get('role'), 'end_of_participation': r.get('endOfParticipation'),
                    'reported_active': r.get('active'), 'website': r.get('organizationURL'),
                    'ror_id_candidate': match,
                    'ror_match_method': 'unique_normalised_name_and_country_candidate' if match else 'unmatched',
                    'ror_match_verified': False,
                })
            projects, total = [], 0
            for r in rows('project.csv'):
                total += 1
                if r['id'] not in project_ids:
                    continue
                all_project_ids.add(r['id'])
                projects.append({
                    'project_id': r['id'], 'programme': programme, 'acronym': r.get('acronym'),
                    'title': r.get('title'), 'objective': r.get('objective'),
                    'start_date': r.get('startDate'), 'end_date': r.get('endDate'),
                    'reported_status': r.get('status'), 'updated_at': r.get('contentUpdateDate'),
                    'funding_scheme': r.get('fundingScheme'), 'keywords': r.get('keywords'),
                    'doi': r.get('grantDoi'),
                    'source_url': 'https://cordis.europa.eu/project/id/' + r['id'],
                    'has_european_higher_education_participant': r['id'] in hes_by_project,
                    'coverage_level': 'project_description' if r.get('objective') else 'project_metadata_only',
                })
            for record in projects:
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}:\d{2})?', record['updated_at'] or ''):
                    raise ValueError('Invalid project update date: '+record['project_id'])
            ids = {r['project_id'] for r in projects}
            if len(ids) != len(projects):
                raise ValueError('Duplicate project ID within programme')
            if not all(r['project_id'] in ids for r in links):
                raise ValueError('Dangling participation')
            all_higher_education_project_ids.update(r['project_id'] for r in projects if r['has_european_higher_education_participant'])
            statuses = Counter(r['reported_status'] for r in projects)
            dated_current = sum(bool(r['start_date'] and r['end_date'] and r['start_date'] <= research_date <= r['end_date']) for r in projects)
            write_lines(programme + '_projects.jsonl.gz', projects)
            write_lines(programme + '_europe_participations.jsonl.gz', links)
            write_lines(programme + '_extended_participations_review.jsonl.gz', extended)
            stats['programmes'][programme] = {
                'source_project_rows': total, 'projects_with_european_participant': len(projects),
                'projects_with_european_higher_education_participant': len(hes_by_project),
                'unique_european_hes_organisation_ids': len({r['organisationID'] for r in hes_rows}),
                'european_participation_rows': len(european),
                'higher_education_participation_rows': len(hes_rows),
                'participation_rows_with_ror_name_match_candidate': matches,
                'projects_with_objective': sum(bool(r['objective']) for r in projects),
                'schedule_overlaps_research_date': dated_current,
                'schedule_overlaps_and_not_closed_or_terminated': sum(bool(r['start_date'] and r['end_date'] and r['start_date'] <= research_date <= r['end_date'] and r['reported_status'] not in ['CLOSED', 'TERMINATED']) for r in projects),
                'latest_record_update': max(r['updated_at'] for r in projects),
                'oldest_record_update': min(r['updated_at'] for r in projects),
                'records_updated_since_2026_01_01': sum(r['updated_at'] >= '2026-01-01' for r in projects),
                'source_project_file_timestamp': '-'.join(str(v).zfill(2) for v in z.getinfo(next(n for n in z.namelist() if Path(n).name == 'project.csv')).date_time[:3]),
                'validated_update_dates': len(projects),
                'status_counts': dict(statuses),
                'warning': 'HES is a higher/secondary education category, not a verified count of universities. Name matches are unverified candidates. A date overlap is not confirmation of active operation or collaboration availability.',
            }
    stats['combined'] = {'unique_project_ids': len(all_project_ids), 'unique_european_hes_organisation_ids': len(all_hes_ids), 'unique_projects_with_european_higher_education_participant': len(all_higher_education_project_ids)}
    stats['retained_archives'] = [dict(file=p.name, bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in RAW.glob('*.zip')]
    dump('coverage_summary.json', stats)
    return stats


if __name__ == '__main__':
    print(json.dumps(build_inventory(), indent=2))
