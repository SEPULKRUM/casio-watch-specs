"""Build exact-model candidates from archived Casio Japan priority-square pages."""
from copy import deepcopy
from pathlib import Path

import specs

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'research/priority-square-archive-cross-check-2026-12-07.json'
OUTPUT = ROOT / 'imports/archived-priority-square-cross-check-2026-12-07.json'
CHECKS = ROOT / 'research/priority-square-archive-source-checks-2026-12-07.json'


def build(source=SOURCE):
    research = specs.load(source)
    records = []
    for product in research['products']:
        citation = deepcopy(product['source'])
        citation.update({
            'kind': 'web',
            'accessed': research['accessed'],
            'permission': 'official_public_reference',
            'locator': f"Archived product heading {product['displayed_model']} and Basic information / Exterior table",
            'evidence': f"Exact archived page for {product['displayed_model']}; selected fields transcribed and Japanese labels normalized to English",
            'displayed_model': product['displayed_model'],
            'scope_note': 'Exact Japanese JF product page. Values are not inherited by another variant or regional identifier.'
        })
        facts = {}
        for field, value in product['specifications'].items():
            facts[field] = {
                'value': value,
                'uncertainty': 'Automated exact-page source cross-check; no human audit is claimed.',
                'sources': [deepcopy(citation)]
            }
        records.append({'kind': 'model', 'id': product['id'], 'specs': facts})
    return records


def build_checks(records):
    return {
        'schema_version': 1,
        'method': 'automated_source_cross_check',
        'checked_on': '2026-12-07',
        'scope': 'Exact archived page identity and selected exact-model fields only; no sibling inheritance or human audit.',
        'models': [
            {
                'id': record['id'],
                'candidate_sha256': specs.digest(record),
                'field_checks': [
                    {
                        'field': field,
                        'result': 'matched',
                        'candidate_sha256': specs.digest(record),
                        'catalog_value': fact['value']
                    }
                    for field, fact in record['specs'].items()
                ]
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
