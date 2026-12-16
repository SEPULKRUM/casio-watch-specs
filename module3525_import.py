"""Keep exact-model Module 3525 observations separate from movement specifications."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

import specs

REFERENCE = 'research/supplied-module3525-2026-12-10.json'
IMPORT = 'imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-module3525.json'
WEB = 'web/module3525-data.mjs'
MASTER = 'research/supplied-2026-master-corrections-2026-11-17.json'
FIELD = 'module_3525_evidence'
PHYSICAL_FIELDS = {'dimensions_mm', 'weight_g', 'case_material', 'band_material',
                   'glass', 'water_resistance_rating', 'water_resistance_m',
                   'water_resistance_bar', 'color', 'case_finish', 'display_polarity'}


def fact(notes, identifier, field, value, source_ids=(), scope=''):
    """Cite the normalized intake and only the exact official observations named."""
    sources = [{'kind': 'user_provided', 'provided_by': notes['provided_by'],
                'permission': 'user_provided', 'reference': REFERENCE,
                'source_sha256': specs.digest(notes), 'accessed': notes['received'],
                'locator': identifier + ' / ' + field,
                'evidence': scope or identifier + ': ' + field}]
    for source_id in source_ids:
        source = notes['sources'][source_id]
        url = source['url']
        host = urlsplit(url).hostname or ''
        if not (url.startswith('https://') and
                any(host == domain or host.endswith('.' + domain)
                    for domain in ('casio.com', 'casio.jp', 'casio.co.jp'))):
            raise ValueError('Exact manufacturer evidence required: ' + source_id)
        sources.append({'kind': 'web', 'permission': 'official_public_reference',
                        'url': url, 'accessed': source.get('checked_on', notes['received']),
                        'locator': identifier + ' / ' + field,
                        'evidence': scope or source.get('evidence', source.get('scope', field)),
                        'scope_note': source.get('scope', 'Exact source observation; no sibling or fitment inference'),
                        **({'snapshot_sha256': source['sha256']} if source.get('sha256') else {})})
    return {'value': copy.deepcopy(value), 'uncertainty': scope or
            'Source observations checked within their stated scope; independent review pending.',
            'sources': sources}


def payload(root):
    root = Path(root)
    notes = specs.load(root / REFERENCE)
    records = []
    updates = []
    aliases = {alias: row['model'] for row in notes['variants'] for alias in row['aliases']}
    for row in notes['variants']:
        identifier = row['model']
        records.append({'kind': 'model', 'id': identifier, 'specs': {
            FIELD: fact(notes, identifier, FIELD, row, row['source_ids'],
                        'Exact watch observations and supplied decoder tokens; functions belong to Module 3525 and exterior properties remain on this exact watch.')}})
        for alias in row['aliases']:
            evidence = {'model': alias, 'canonical_model': identifier,
                        'model_base': row['model_base'], 'japan_reference': row['japan_reference'],
                        'separate_physical_watch': False,
                        'module_association': row['module_association'],
                        'scope': 'Documented reference spelling for the same physical watch; physical facts remain on the canonical record.'}
            records.append({'kind': 'model', 'id': alias, 'specs': {
                FIELD: fact(notes, alias, FIELD, evidence, row['source_ids'], evidence['scope'])}})
        values = {'supplied_aliases': row['aliases']}
        if row['module_association']['status'] == 'individually_confirmed':
            values['module_id'] = '3525'
        values.update({field: value for field, value in row.get('checked_fields', {}).items()
                       if field in PHYSICAL_FIELDS and value is not None})
        for field, value in values.items():
            evidence = row.get('field_evidence', {}).get(field, {})
            source_ids = evidence.get('source_ids', [])
            if field == 'module_id':
                source_ids = [row['module_association']['support_source_id']]
            elif field == 'supplied_aliases':
                source_ids = row['source_ids']
            scope = ('Exact model ' + row['model_base'] + '. ' +
                     ('Individual Casio support page links the Module 3525 guide; shared module is not physical fitment proof.' if field == 'module_id' else
                      'Reference aliases identify one physical watch.' if field == 'supplied_aliases' else
                      'Exact-model manufacturer field transcription; never inherited from a sibling or a movement.'))
            updates.append({'kind': 'model', 'id': identifier, 'field': field,
                            'fact': fact(notes, identifier, field, value, source_ids, scope)})
    profile = notes['module_profile']
    records.append({'kind': 'module', 'id': '3525', 'specs': {
        FIELD: fact(notes, '3525', FIELD, profile, profile['source_ids'],
                    'Module 3525 operating-guide functions only. Case, construction, display polarity, glass, band, dimensions, weight and water resistance are watch properties.')}})
    for field, value in profile.get('checked_fields', {}).items():
        if field not in specs.MODULE_FIELDS or field in PHYSICAL_FIELDS:
            raise ValueError('Watch property or unsupported field on module: ' + field)
        updates.append({'kind': 'module', 'id': '3525', 'field': field,
                        'fact': fact(notes, '3525', field, value, profile['source_ids'],
                                     'Module 3525 manual specification; no physical compatibility or watch exterior claim. ' + profile.get('field_notes', {}).get(field, ''))})
    identifiers = list(dict.fromkeys([*[row['model'] for row in notes['variants']], *aliases]))
    data = {'schema_version': 1, 'source_reference': REFERENCE,
            'source_sha256': specs.digest(notes),
            'source_file_sha256': hashlib.sha256((root / REFERENCE).read_bytes()).hexdigest(),
            'source_document_sha256': notes['source_documents'][0]['sha256'],
            'received': notes['received'], 'watch_identifiers': identifiers,
            'physical_model_ids': [row['model'] for row in notes['variants']],
            'clock_identifiers': [], 'uncertain_identifiers': [],
            'identifier_occurrences': identifiers, 'category_resolutions': dict.fromkeys(identifiers, 'watch'),
            'records': [{'kind': r['kind'], 'id': r['id'],
                         'specs': {field: f['value'] for field, f in r['specs'].items()}} for r in records],
            'updates': updates, 'variants': notes['variants'], 'aliases': aliases,
            'module_profile': profile, 'prefix_policies': notes['prefix_policies'],
            'sources': notes['sources'], 'cautions': notes['cautions'],
            'reconciliation': notes['reconciliation'],
            'independent_source_checks': notes['independent_source_checks']}
    return records, data


def apply_to_catalog(catalog, root):
    _, data = payload(root)
    history = copy.deepcopy(catalog.get('report', {}).get('module3525_update', {}).get('superseded_or_retained', []))

    def remember(change):
        if change not in history:
            history.append(copy.deepcopy(change))

    for update in data['updates']:
        kind, identifier, field = update['kind'], update['id'], update['field']
        target = catalog['modules' if kind == 'module' else 'models'].setdefault(identifier, {'id': identifier, 'specs': {}})
        current = target['specs'].get(field)
        incoming = copy.deepcopy(update['fact'])
        if field == 'module_id' and (target['specs'].get('module_candidates') or
                                     (target.get('module') is not None and str(target['module']) != incoming['value'])):
            remember({'kind': kind, 'id': identifier, 'field': field,
                      'retained_ambiguous': True, 'incoming': incoming,
                      'reason': 'Existing documented module ambiguity or legacy association requires separate review; candidates are retained.'})
            continue
        if current and current.get('status') == 'verified':
            if current['value'] != incoming['value']:
                remember({'kind': kind, 'id': identifier, 'field': field,
                          'retained_verified': True, 'incoming': incoming})
            continue
        if kind == 'model' and field in PHYSICAL_FIELDS and current and current.get('value') is not None and current['value'] != incoming['value']:
            remember({'kind': kind, 'id': identifier, 'field': field,
                      'retained_prior_detail': True, 'retained_fact': copy.deepcopy(current),
                      'incoming': incoming, 'date': data['received'],
                      'reason': 'Prior exact-model physical detail retained; new differing or shorter wording remains a dated source observation.'})
            continue
        if field == 'supplied_aliases' and current:
            incoming['value'] = list(dict.fromkeys([*current['value'], *incoming['value']]))
        if current and current['value'] == incoming['value']:
            additions = [source for source in incoming['sources'] if source not in current['sources']]
            if additions:
                remember({'kind': kind, 'id': identifier, 'field': field,
                          'superseded_fact': copy.deepcopy(current), 'date': data['received'],
                          'reason': 'Additional exact-source corroboration; value unchanged.'})
                current['sources'].extend(copy.deepcopy(additions))
            continue
        if current:
            remember({'kind': kind, 'id': identifier, 'field': field,
                      'superseded_fact': copy.deepcopy(current), 'new': incoming, 'date': data['received']})
        target['specs'][field] = {**incoming, 'status': 'pending_review'}
    catalog.setdefault('report', {})['module3525_update'] = {
        **copy.deepcopy(data['reconciliation']), 'source_reference': REFERENCE,
        'superseded_or_retained': history}
    return catalog


def update_master(root):
    """Enrich exactly three existing 2026 watches; append immutable dated snapshots."""
    root = Path(root)
    notes = specs.load(root / REFERENCE)
    path = root / MASTER
    master = specs.load(path)
    event_type = 'Module 3525 exact-model and operating-guide observations2026-12-10'
    checksum = notes['source_documents'][0]['sha256']
    if any(event.get('type') == event_type and event.get('source_document_sha256') == checksum
           for event in master['update_history']):
        return master
    by_id = {row['model']: row for row in master['models']}
    if len(by_id) != notes['reconciliation']['starting_master_records']:
        raise ValueError('Master changed since exact-identity reconciliation')
    updated = []
    for row in notes['variants']:
        if row['model'] not in notes['reconciliation']['existing_models']:
            continue
        record = by_id[row['model']]
        old = copy.deepcopy(record)
        record['module_3525_observation_as_of_2026_12_10'] = copy.deepcopy(row)
        record['official_product_url'] = row['official_product_url']
        record['official_support_url'] = row['official_support_url']
        record['regional_aliases'] = list(dict.fromkeys([*record.get('regional_aliases', []), *row['aliases']]))
        if row['module_association']['status'] == 'individually_confirmed' and not record.get('module_candidates'):
            if record.get('module_number') is None:
                record['module_number'] = '3525'
        record['module_3525_source_verification_2026_12_10'] = copy.deepcopy(row['module_association'])
        measurements = record.setdefault('model_specific_measurements', {})
        dimensions = row.get('checked_fields', {}).get('dimensions_mm', {})
        for destination, source in [('length_mm', 'length'), ('width_mm', 'width'), ('thickness_mm', 'thickness')]:
            if measurements.get(destination) is None and source in dimensions:
                measurements[destination] = dimensions[source]
        if measurements.get('weight_g') is None and row.get('checked_fields', {}).get('weight_g') is not None:
            measurements['weight_g'] = row['checked_fields']['weight_g']
        official = record.setdefault('official_model_specifications', {})
        for field, destination in [('case_material', 'case_bezel_material'), ('band_material', 'band_material'),
                                   ('glass', 'crystal'), ('water_resistance_rating', 'water_resistance')]:
            if official.get(destination) is None and row.get('checked_fields', {}).get(field) is not None:
                official[destination] = row['checked_fields'][field]
        if official and 'verified_from' not in official:
            official.update(verified_from=row['official_product_url'], checked_on=notes['received'],
                            scope='Exact-watch manufacturer fields; module functions and exterior compatibility remain separate.')
        record['outstanding_model_specific_verification_fields'] = [field for field in record.get('outstanding_model_specific_verification_fields', [])
                                                                  if field != 'module_number' or record.get('module_number') is None]
        master['dated_field_changes'].append({'model': row['model'], 'field': 'module_3525_exact_model_observation',
                                              'previous_value': old, 'new_value': copy.deepcopy(record),
                                              'date': notes['received'], 'source_document_sha256': checksum,
                                              'source_url': row['official_support_url'],
                                              'reason': 'Exact model support guide independently checked; preserve all prior physical, decoder and release observations.'})
        updated.append(row['model'])
    if set(updated) != set(notes['reconciliation']['existing_models']) or len(master['models']) != notes['reconciliation']['resulting_master_records']:
        raise ValueError('Module update must retain the 234-record master and match exactly three existing watches')
    profile = notes['module_profile']
    supplement = {'module': '3525', 'specifications': copy.deepcopy(profile['checked_fields']),
                  'source_urls': [notes['sources'][source_id]['url'] for source_id in profile['source_ids']],
                  'checked_on': notes['received'], 'scope': profile['scope']}
    old_modules = copy.deepcopy(master.get('module_updates', []))
    master.setdefault('module_updates', []).append(supplement)
    master['dated_field_changes'].append({'model': 'module:3525', 'field': 'module_3525_operating_guide_observation',
                                          'previous_value': old_modules, 'new_value': copy.deepcopy(supplement),
                                          'date': notes['received'], 'source_document_sha256': checksum,
                                          'source_url': profile['manual_url'], 'reason': profile['scope']})
    master.setdefault('supplemental_sources', []).append({**notes['source_documents'][0], 'received': notes['received'],
                                                        'reference': REFERENCE, 'new_physical_models': 0,
                                                        'existing_physical_observations': len(updated)})
    master['update_history'].append({'type': event_type, 'date': notes['received'],
                                    'source_document_sha256': checksum, 'starting_records': len(by_id),
                                    'resulting_records': len(by_id), 'newly_added_models': 0,
                                    'updated_models': updated, 'historical_models_excluded': notes['reconciliation']['historical_models'],
                                    'scope': 'Individual model/support observations and module-only manual functions; no release-date or fitment inference.'})
    master['received'] = notes['received']
    path.write_text(json.dumps(master, ensure_ascii=False, indent=2) + '\n')
    return master


def artifacts(root):
    records, data = payload(root)
    return {IMPORT: json.dumps(records, ensure_ascii=False, indent=2) + '\n',
            WEB: 'export const module3525=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--update-master', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.update_master:
        update_master(root)
    for name, content in artifacts(root).items():
        path = root / name
        if args.check:
            if path.read_text() != content:
                raise ValueError('Stale Module 3525 source artifact: ' + name)
        else:
            path.write_text(content)


if __name__ == '__main__':
    main()
