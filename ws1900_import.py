"""Import three WS-1900H watches and scoped contextual code evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

import specs

REFERENCE = 'research/supplied-ws1900-2026-12-25.json'
IMPORT = 'imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-ws1900.json'
WEB = 'web/ws1900-data.mjs'
MASTER = 'research/supplied-2026-master-corrections-2026-11-17.json'
FIELD = 'ws1900_evidence'
MODEL_IDS = {'WS-1900H-1AV', 'WS-1900H-2AV', 'WS-1900H-3AV'}
PHYSICAL_FIELDS = {'dimensions_mm', 'weight_g', 'case_material', 'band_material',
                   'glass', 'water_resistance_rating', 'water_resistance_m',
                   'water_resistance_bar', 'color', 'case_finish', 'display_polarity'}
EVENT = 'WS-1900H three-watch exact-source addition2026-12-25'


def fact(notes, identifier, field, value, source_ids=(), scope=''):
    """Bind supplied interpretations and individual primary observations separately."""
    sources = [{'kind': 'user_provided', 'provided_by': notes['provided_by'],
                'permission': 'user_provided', 'reference': REFERENCE,
                'source_sha256': specs.digest(notes), 'accessed': notes['received'],
                'locator': identifier + ' / ' + field,
                'evidence': scope or identifier + ': ' + field}]
    for source_id in dict.fromkeys(source_ids):
        source = notes['sources'][source_id]
        url = source['url']
        original = urlsplit(source.get('original_url', url))
        official = (original.hostname == 'casiosupport.zendesk.com' or any(
            original.hostname == domain or (original.hostname or '').endswith('.' + domain)
            for domain in ('casio.com', 'casio.jp', 'casio.co.jp')))
        # Secondary references remain dated supplied evidence, never manufacturer citations.
        if not official:
            continue
        if original.scheme != 'https' or original.username or original.password:
            raise ValueError('Invalid manufacturer source: ' + source_id)
        citation = {'kind': 'web', 'permission': 'official_public_reference',
                    'url': url, 'accessed': source.get('checked_on', notes['received']),
                    'locator': source.get('locator', identifier + ' / ' + field),
                    'evidence': scope or source.get('scope', field),
                    'scope_note': source.get('scope', 'Exact source observation; no sibling inheritance')}
        for key in ('snapshot_sha256', 'original_url', 'archive_timestamp'):
            if source.get(key):
                citation[key] = source[key]
        if urlsplit(url).hostname == 'web.archive.org':
            specs.validate_archive_source(citation)
        sources.append(citation)
    return {'value': copy.deepcopy(value), 'uncertainty': scope or
            'Individual observations and owner interpretations retain their evidence scope; review pending.',
            'sources': sources}


def payload(root):
    root = Path(root)
    notes = specs.load(root / REFERENCE)
    variants = notes['variants']
    if len(variants) != 3 or {row['model'] for row in variants} != MODEL_IDS:
        raise ValueError('WS-1900 intake must contain exactly three physical variants')
    records, updates = [], []
    aliases = {alias: row['model'] for row in [*variants, *notes['context_examples']]
               for alias in row['aliases']}
    for row in [*variants, *notes['context_examples']]:
        identifier = row['model']
        scope = row['scope']
        records.append({'kind': 'model', 'id': identifier, 'specs': {
            FIELD: fact(notes, identifier, FIELD, row, row['source_ids'], scope)}})
        for alias in row.get('aliases', []):
            evidence = {'model': alias, 'canonical_model': identifier,
                        'separate_physical_watch': False,
                        'alias_evidence': row.get('alias_evidence', {}).get(alias),
                        'scope': 'Exact documented reference spelling for this physical configuration; not an additional watch.'}
            records.append({'kind': 'model', 'id': alias, 'specs': {
                FIELD: fact(notes, alias, FIELD, evidence,
                            row.get('alias_evidence', {}).get(alias, {}).get('source_ids', []),
                            evidence['scope'])}})
        values = {field: copy.deepcopy(value) for field, value in row.get('checked_fields', {}).items()
                  if field in PHYSICAL_FIELDS and value is not None}
        details = copy.deepcopy(row.get('details', {}))
        if details:
            values['supplied_model_details'] = details
        if identifier in MODEL_IDS:
            values['series'] = row['family']
            if row['aliases']:
                values['supplied_aliases'] = row['aliases']
            association = row['module_association']
            if association.get('primary_association_confirmed') and association.get('proof_kind') == 'exact_live_product_metadata':
                values['module_id'] = str(association['module_number'])
            else:
                values['reported_module_claim'] = copy.deepcopy(association)
        for field, value in values.items():
            source_ids = row.get('field_evidence', {}).get(field, {}).get('source_ids', [])
            if field == 'module_id':
                source_ids = row['module_association']['proof_source_ids']
            elif field in ('series', 'supplied_aliases'):
                source_ids = row['identity_source_ids']
            elif field == 'supplied_model_details':
                source_ids = row.get('detail_source_ids', row['source_ids'])
            field_scope = ('Exact model ' + identifier + '. ' +
                           (row['module_association']['scope'] if field == 'module_id' else
                            'Watch-specific dated details retain primary, visual and supplied confidence; functions remain separate from case construction.' if field == 'supplied_model_details' else
                            'Exact-model field observation; no regional spelling is assumed equivalent and no sibling specifications are inherited.'))
            updates.append({'kind': 'model', 'id': identifier, 'field': field,
                            'fact': fact(notes, identifier, field, value, source_ids, field_scope)})
    for identifier, profile in notes['module_profiles'].items():
        records.append({'kind': 'module', 'id': identifier, 'specs': {
            FIELD: fact(notes, identifier, FIELD, profile, profile['source_ids'], profile['scope'])}})
        for field, value in profile.get('checked_fields', {}).items():
            if field not in specs.MODULE_FIELDS or field in PHYSICAL_FIELDS or field == FIELD:
                raise ValueError('Unsupported or physical module property: ' + field)
            updates.append({'kind': 'module', 'id': identifier, 'field': field,
                            'fact': fact(notes, identifier, field, value, profile['source_ids'], profile['scope'])})
    identifiers = list(dict.fromkeys([*[row['model'] for row in variants],
                                     *aliases, *[row['model'] for row in notes['context_examples']]]))
    data = {'schema_version': 1, 'source_reference': REFERENCE,
            'source_sha256': specs.digest(notes),
            'source_file_sha256': hashlib.sha256((root / REFERENCE).read_bytes()).hexdigest(),
            'source_document_sha256': notes['source_documents'][0]['sha256'],
            'received': notes['received'], 'updated': notes['updated'],
            'watch_identifiers': identifiers, 'physical_model_ids': [row['model'] for row in variants],
            'clock_identifiers': [], 'uncertain_identifiers': [], 'identifier_occurrences': identifiers,
            'category_resolutions': dict.fromkeys(identifiers, 'watch'),
            'records': [{'kind': row['kind'], 'id': row['id'],
                         'specs': {field: value['value'] for field, value in row['specs'].items()}} for row in records],
            'updates': updates, 'variants': variants, 'context_examples': notes['context_examples'],
            'aliases': aliases, 'module_profiles': notes['module_profiles'],
            'prefix_policies': notes['prefix_policies'], 'sources': notes['sources'],
            'cautions': notes['cautions'], 'reconciliation': notes['reconciliation'],
            'independent_source_checks': notes['independent_source_checks']}
    return records, data


def apply_to_catalog(catalog, root):
    """Enrich exact records while retaining reviewed facts, richer detail and history."""
    _, data = payload(root)
    history = copy.deepcopy(catalog.get('report', {}).get('ws1900_update', {}).get('superseded_or_retained', []))

    def remember(change):
        change = {'date': data['updated'], **change}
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
                      'reason': 'Existing documented ambiguity or different legacy module retained for separate review.'})
            continue
        if current and current.get('status') == 'verified':
            if current['value'] != incoming['value']:
                remember({'kind': kind, 'id': identifier, 'field': field,
                          'retained_verified': True, 'retained_fact': copy.deepcopy(current), 'incoming': incoming})
            continue
        if (current and current.get('value') is not None and current['value'] != incoming['value']
                and (field in PHYSICAL_FIELDS or field == 'supplied_model_details' or kind == 'module')):
            remember({'kind': kind, 'id': identifier, 'field': field,
                      'retained_prior_detail': True, 'retained_fact': copy.deepcopy(current),
                      'incoming': incoming,
                      'reason': 'Prior exact-source detail retained; new differing or shorter wording remains a dated observation.'})
            continue
        if field == 'supplied_aliases' and current:
            incoming['value'] = list(dict.fromkeys([*current['value'], *incoming['value']]))
        if current and current['value'] == incoming['value']:
            additions = [source for source in incoming['sources'] if source not in current.get('sources', [])]
            if additions:
                remember({'kind': kind, 'id': identifier, 'field': field,
                          'superseded_fact': copy.deepcopy(current),
                          'reason': 'Additional exact-source corroboration; value unchanged.'})
                current.setdefault('sources', []).extend(copy.deepcopy(additions))
            continue
        if current:
            remember({'kind': kind, 'id': identifier, 'field': field,
                      'superseded_fact': copy.deepcopy(current), 'new': incoming})
        target['specs'][field] = {**incoming, 'status': 'pending_review'}
    catalog.setdefault('report', {})['ws1900_update'] = {
        **copy.deepcopy(data['reconciliation']), 'source_reference': REFERENCE,
        'superseded_or_retained': history}
    return catalog


def update_master(root):
    """Append three current identities once; preserve all older rows and event snapshots."""
    root = Path(root)
    notes = specs.load(root / REFERENCE)
    path = root / MASTER
    master = specs.load(path)
    checksum = notes['source_documents'][0]['sha256']
    matching = [event for event in master['update_history'] if event.get('type') == EVENT]
    if matching:
        if len(matching) != 1 or matching[0].get('source_document_sha256') != checksum:
            raise ValueError('WS master event source differs; explicit dated reconciliation required')
        return master
    prior = copy.deepcopy(master)
    prior_ids = {row['model'] for row in master['models']}
    if prior_ids & MODEL_IDS or len(master['models']) != notes['reconciliation']['starting_master_records']:
        raise ValueError('WS master starting identities/count differ from the documented baseline')
    for row in notes['variants']:
        identifier = row['model']
        checked = row['checked_fields']
        association = row['module_association']
        dimensions = checked['dimensions_mm']
        record = {'model': identifier, 'brand_line': 'Casio Standard',
                  'release_year': 2026, 'release_month': 'December', 'market': 'UK',
                  'release_date_scope': row['release_date_scope'],
                  'release_status_as_of_2026_12_25': 'UK listed December 2026; coming soon (supplied dated observation)',
                  'description': row['description'], 'source_url': row['official_product_url'],
                  'official_product_url': row['official_product_url'],
                  'model_specific_measurements': {'length_mm': dimensions['length'], 'width_mm': dimensions['width'],
                                                   'thickness_mm': dimensions['thickness'], 'weight_g': checked['weight_g']},
                  'official_model_specifications': {'case_bezel_material': checked['case_material'],
                                                    'band_material': checked['band_material'], 'crystal': checked['glass'],
                                                    'water_resistance': checked['water_resistance_rating'],
                                                    'verified_from': row['official_product_url'], 'checked_on': notes['updated'],
                                                    'scope': 'Exact combined Casio case/bezel listing. Component attribution is qualified separately as primary combined construction plus a secondary component description.'},
                  'module_number': association['module_number'] if association.get('primary_association_confirmed') and association.get('proof_kind') == 'exact_live_product_metadata' else None,
                  'module_association': copy.deepcopy(association),
                  'original_module_claim_2026_12_25': copy.deepcopy(row['original_module_claim']),
                  'regional_aliases': copy.deepcopy(row['aliases']),
                  'regional_references_verified': [{'model_reference': alias, **copy.deepcopy(evidence)}
                                                   for alias, evidence in row.get('alias_evidence', {}).items()],
                  'regional_evidence': copy.deepcopy(row['release_observations']),
                  'latest_availability_observation': copy.deepcopy(row['current_availability_observation']),
                  'official_regional_price': copy.deepcopy(row['price']),
                  'indicative_currency_conversion': copy.deepcopy(row['indicative_usd_conversion']),
                  'us_release_date': None, 'us_msrp': None,
                  'model_code_breakdown': copy.deepcopy(row['model_code_breakdown']),
                  'decoded_model_code': copy.deepcopy(row['decoded_model_code']),
                  'prefer_supplied_interpretations': True,
                  'source_confidence': 'Exact Casio product facts; owner code interpretations and dated supplied observations separately labeled',
                  'ws1900_field_verification_2026_12_28': copy.deepcopy(row['field_evidence']),
                  'outstanding_model_specific_verification_fields': copy.deepcopy(row['unverified_details'])}
        master['models'].append(record)
        master['dated_field_changes'].append({'model': identifier, 'field': 'ws1900_exact_model_addition',
                                              'previous_value': None, 'new_value': copy.deepcopy(record),
                                              'date': notes['received'], 'checked_on': notes['updated'],
                                              'source_document_sha256': checksum, 'source_url': row['official_product_url'],
                                              'reason': 'Add exact Casio Standard physical variant; December UK listing is not a confirmed first sales day.'})
    if len(master['models']) != notes['reconciliation']['resulting_master_records']:
        raise ValueError('WS master resulting count mismatch')
    if master['models'][:-3] != prior['models'] or master['dated_field_changes'][:-3] != prior['dated_field_changes']:
        raise ValueError('Existing master rows or dated snapshots changed')
    master['received'] = notes['updated']
    master['status'] = ('Cumulative2026 database; 237 canonical records after exact-key and documented regional-reference reconciliation. '
                        'Historical source snapshots and partial verification limits remain explicit.')
    master.setdefault('supplemental_sources', []).append({'filename': notes['source_documents'][0]['filename'],
        'sha256': checksum, 'received': notes['received'], 'checked_on': notes['updated'],
        'reference': REFERENCE, 'new_physical_models': 3, 'historical_context_models_added_to_2026': 0})
    master['update_history'].append({'type': EVENT, 'date': notes['received'], 'checked_on': notes['updated'],
        'source_document_sha256': checksum, 'starting_records': len(prior['models']),
        'resulting_records': len(master['models']), 'newly_added_models': 3,
        'added_models': [row['model'] for row in notes['variants']], 'historical_context_models_added': 0,
        'preserved_model_records_sha256': specs.digest(prior['models']),
        'preserved_dated_field_changes_sha256': specs.digest(prior['dated_field_changes']),
        'preserved_model_records': len(prior['models']), 'preserved_dated_field_events': len(prior['dated_field_changes']),
        'regional_alias_policy': 'Only exact documented regional references; V is not automatically a regional suffix.',
        'release_scope': 'UK December 2026 listing and dated coming-soon observation; current availability separately recorded; first worldwide/US sales day unknown.'})
    specs.write(path, master)
    return master


def artifacts(root):
    records, data = payload(root)
    return {IMPORT: json.dumps(records, ensure_ascii=False, indent=2) + '\n',
            WEB: 'export const ws1900=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'}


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
            if not path.exists() or path.read_text() != content:
                raise ValueError('Stale WS-1900 source artifact: ' + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)


if __name__ == '__main__':
    main()
