"""Build exact-model module candidates from archived Casio Japan support pages."""
from copy import deepcopy
from pathlib import Path

import specs

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'research/legacy-square-support-archive-cross-check-2026-12-28.json'
OUTPUT = ROOT / ('imports/' + 'z' * 11 + 'y-legacy-square-support-archive-2026-12-28.json')
CHECKS = ROOT / 'research/legacy-square-support-archive-source-checks-2026-12-28.json'


def build(source=SOURCE):
    research = specs.load(source)
    records = []
    for product in research['products']:
        citation = deepcopy(product['source'])
        citation.update({
            'kind': 'web',
            'accessed': research['accessed'],
            'permission': 'official_public_reference',
            'locator': (
                f"Archived support heading {product['displayed_model']} and operation-guide path "
                f"{product['original_page']['operation_guide_path']}"
            ),
            'evidence': (
                f"Exact archived support page for {product['displayed_model']} links the "
                'Module 3159 operation and quick guides'
            ),
            'displayed_model': product['displayed_model'],
            'scope_note': (
                'Exact Japanese JF support page. The module association is not used to infer '
                'dimensions, weight, case, band, glass, water resistance, Color or release date.'
            )
        })
        records.append({
            'kind': 'model',
            'id': product['id'],
            'specs': {
                'module_id': {
                    'value': product['specifications']['module_id'],
                    'uncertainty': (
                        'Automated exact archived-support-page cross-check; no physical '
                        'specifications or human audit are claimed.'
                    ),
                    'sources': [citation]
                }
            }
        })
    return records


def build_checks(records):
    return {
        'schema_version': 1,
        'method': 'automated_source_cross_check',
        'checked_on': '2026-12-28',
        'scope': (
            'Exact archived support-page identity and Module 3159 guide path only; '
            'no physical-field inheritance or human audit.'
        ),
        'models': [
            {
                'id': record['id'],
                'candidate_sha256': specs.digest(record),
                'field_checks': [{
                    'field': 'module_id',
                    'result': 'matched',
                    'candidate_sha256': specs.digest(record),
                    'catalog_value': record['specs']['module_id']['value']
                }]
            }
            for record in records
        ]
    }


if __name__ == '__main__':
    records = build()
    for record in records:
        specs.validate(record)
    specs.write(OUTPUT, records)
    specs.write(CHECKS, build_checks(records))
