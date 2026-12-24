"""Import four historical MUSIC NIGHT TOKYO watches with exact-source evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

import specs

REFERENCE = 'research/supplied-mnt-2026-12-24.json'
IMPORT = 'imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-mnt.json'
WEB = 'web/mnt-data.mjs'
MASTER = 'research/supplied-2026-master-corrections-2026-11-17.json'
FIELD = 'mnt_evidence'
PHYSICAL_FIELDS = {'dimensions_mm', 'weight_g', 'case_material', 'band_material',
                   'glass', 'water_resistance_rating', 'water_resistance_m',
                   'water_resistance_bar', 'color', 'case_finish', 'display_polarity'}
BASE_MODELS = {'DW-5600MNT-1', 'DW-5600MNT-8', 'AW-500MNT-1A', 'AW-500MNT-8A'}


def fact(notes, identifier, field, value, source_ids=(), scope=''):
    """Cite supplied observations separately from individually checked Casio sources."""
    sources = [{'kind': 'user_provided', 'provided_by': notes['provided_by'],
                'permission': 'user_provided', 'reference': REFERENCE,
                'source_sha256': specs.digest(notes), 'accessed': notes['received'],
                'locator': identifier + ' / ' + field,
                'evidence': scope or identifier + ': ' + field}]
    for source_id in dict.fromkeys(source_ids):
        source = notes['sources'][source_id]
        url = source['url']
        parsed = urlsplit(source.get('original_url', url))
        if (parsed.scheme != 'https' or parsed.username or parsed.password
                or not any(parsed.hostname == domain or (parsed.hostname or '').endswith('.' + domain)
                           for domain in ('casio.com', 'casio.jp', 'casio.co.jp'))):
            raise ValueError('Exact manufacturer evidence required: ' + source_id)
        citation = {'kind': 'web', 'permission': 'official_public_reference',
                    'url': url, 'accessed': source.get('checked_on', notes['received']),
                    'locator': source.get('locator', identifier + ' / ' + field),
                    'evidence': scope or source.get('evidence', source.get('scope', field)),
                    'scope_note': source.get('scope', 'Exact source observation; no sibling or physical fitment inference')}
        checksum = source.get('snapshot_sha256', source.get('sha256'))
        if checksum:
            citation['snapshot_sha256'] = checksum
        for key in ('original_url', 'archive_timestamp'):
            if source.get(key):
                citation[key] = source[key]
        if urlsplit(url).hostname == 'web.archive.org':
            specs.validate_archive_source(citation)
        sources.append(citation)
    return {'value': copy.deepcopy(value), 'uncertainty': scope or
            'Exact source observations retain their stated scope; independent review pending.',
            'sources': sources}


def payload(root):
    root = Path(root)
    notes = specs.load(root / REFERENCE)
    variants = notes['variants']
    if (len(variants) != 4 or {row['model_base'] for row in variants} != BASE_MODELS
            or notes['reconciliation']['new_2026_physical_models'] != 0):
        raise ValueError('MNT intake must describe exactly four historical physical watches')
    records, updates = [], []
    aliases = {alias: row['model'] for row in variants for alias in row['aliases']}
    for row in variants:
        identifier = row['model']
        scope = ('Exact historical MUSIC NIGHT TOKYO watch. Supplied decoder meanings and source observations '
                 'retain their individual confidence; movement functions and physical watch properties remain separate.')
        records.append({'kind': 'model', 'id': identifier, 'specs': {
            FIELD: fact(notes, identifier, FIELD, row, row['source_ids'], scope)}})
        for alias in row['aliases']:
            evidence = {'model': alias, 'canonical_model': identifier,
                        'model_base': row['model_base'], 'japan_reference': row['japan_reference'],
                        'separate_physical_watch': False,
                        'module_association': copy.deepcopy(row['module_association']),
                        'scope': 'Documented reference spelling for this same physical watch; facts remain on its preserved canonical record.'}
            records.append({'kind': 'model', 'id': alias, 'specs': {
                FIELD: fact(notes, alias, FIELD, evidence, row['source_ids'], evidence['scope'])}})
        checked = row.get('checked_fields', {})
        details = {field: copy.deepcopy(checked[field]) for field in
                   ('display', 'construction', 'band_fit_mm', 'neobrite',
                    'first_japan_release_month', 'msrp_jpy_tax_included')
                   if checked.get(field) is not None}
        details['release_date_scope'] = row['release_date_scope']
        details['price_scope'] = 'Historical original Japan MSRP including tax; June 2021 collection, not a current offer or 2026 release.'
        values = {'supplied_aliases': row['aliases'], 'series': row['family'],
                  'supplied_model_details': details}
        association = row['module_association']
        if association['status'] in ('individually_confirmed', 'individually_confirmed_product_metadata'):
            values['module_id'] = str(association['module_number'])
        elif association.get('candidates'):
            values['module_candidates'] = association['candidates']
        values.update({field: value for field, value in row.get('checked_fields', {}).items()
                       if field in PHYSICAL_FIELDS and value is not None})
        for field, value in values.items():
            evidence = row.get('field_evidence', {}).get(field, {})
            source_ids = evidence.get('source_ids', [])
            if field in ('module_id', 'module_candidates'):
                source_ids = association['proof_source_ids']
            elif field == 'supplied_model_details':
                source_ids = list(dict.fromkeys(source_id for detail in details
                                  for source_id in row.get('field_evidence', {}).get(detail, {}).get('source_ids', [])))
            elif field in ('supplied_aliases', 'series'):
                source_ids = row['identity_source_ids']
            field_scope = ('Exact model ' + row['model_base'] + '. ' +
                           (association['scope'] if field in ('module_id', 'module_candidates') else
                            'Documented regional reference identifies one physical watch.' if field == 'supplied_aliases' else
                            'Exact model family usage; no universal letter-by-letter prefix expansion.' if field == 'series' else
                            'Checked watch display, construction, band fit and any Neobrite markings; June 2021 Japan month and original Japan tax-inclusive MSRP retain their historical market scope. No movement functions or worldwide release date are asserted.' if field == 'supplied_model_details' else
                            'Exact-model manufacturer field transcription; never inherited from a sibling or a movement.'))
            updates.append({'kind': 'model', 'id': identifier, 'field': field,
                            'fact': fact(notes, identifier, field, value, source_ids, field_scope)})
    for identifier, profile in notes['module_profiles'].items():
        scope = ('Operating-guide functions for Module ' + identifier +
                 ' only. Neobrite, case, band, glass, dimensions, weight, water resistance and display polarity are watch properties. ' + profile['scope'])
        records.append({'kind': 'module', 'id': identifier, 'specs': {
            FIELD: fact(notes, identifier, FIELD, profile, profile['source_ids'], scope)}})
        for field, value in profile.get('checked_fields', {}).items():
            if field not in specs.MODULE_FIELDS or field in PHYSICAL_FIELDS or field == FIELD:
                raise ValueError('Watch property or unsupported field on module: ' + field)
            updates.append({'kind': 'module', 'id': identifier, 'field': field,
                            'fact': fact(notes, identifier, field, value, profile['source_ids'],
                                         'Module ' + identifier + ' manual specification; no physical fitment claim. ' +
                                         profile.get('field_notes', {}).get(field, profile['scope']))})
    identifiers = list(dict.fromkeys([*[row['model'] for row in variants],
                                     *[row['model_base'] for row in variants], *aliases]))
    data = {'schema_version': 1, 'source_reference': REFERENCE,
            'source_sha256': specs.digest(notes),
            'source_file_sha256': hashlib.sha256((root / REFERENCE).read_bytes()).hexdigest(),
            'source_document_sha256': notes['source_documents'][0]['sha256'],
            'received': notes['received'], 'watch_identifiers': identifiers,
            'physical_model_ids': [row['model'] for row in variants],
            'clock_identifiers': [], 'uncertain_identifiers': [],
            'identifier_occurrences': identifiers, 'category_resolutions': dict.fromkeys(identifiers, 'watch'),
            'records': [{'kind': row['kind'], 'id': row['id'],
                         'specs': {field: value['value'] for field, value in row['specs'].items()}} for row in records],
            'updates': updates, 'variants': variants, 'aliases': aliases,
            'module_profiles': notes['module_profiles'], 'prefix_policies': notes['prefix_policies'],
            'collection': notes['collection'], 'sources': notes['sources'], 'cautions': notes['cautions'],
            'reconciliation': notes['reconciliation'],
            'independent_source_checks': notes['independent_source_checks']}
    return records, data


def apply_to_catalog(catalog, root):
    """Enrich exact records while retaining reviewed facts, detail and dated snapshots."""
    _, data = payload(root)
    history = copy.deepcopy(catalog.get('report', {}).get('mnt_update', {}).get('superseded_or_retained', []))

    def remember(change):
        change = {'date': data['received'], **change}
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
                      'reason': 'Existing documented ambiguity or a different legacy module remains for separate review; source observations do not silently resolve prior records.'})
            continue
        if field == 'module_candidates' and (target['specs'].get('module_id') or target.get('module')):
            remember({'kind': kind, 'id': identifier, 'field': field,
                      'retained_prior_association': True, 'incoming': incoming,
                      'reason': 'A combined manual does not replace an existing exact-model module association.'})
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
                      'reason': 'Prior exact-source detail retained; differing or shorter wording remains a dated observation.'})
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
    catalog.setdefault('report', {})['mnt_update'] = {
        **copy.deepcopy(data['reconciliation']), 'source_reference': REFERENCE,
        'superseded_or_retained': history}
    return catalog


def artifacts(root):
    records, data = payload(root)
    return {IMPORT: json.dumps(records, ensure_ascii=False, indent=2) + '\n',
            WEB: 'export const mnt=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    for name, content in artifacts(root).items():
        path = root / name
        if args.check:
            if not path.exists() or path.read_text() != content:
                raise ValueError('Stale MNT source artifact: ' + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)


if __name__ == '__main__':
    main()
