import copy
import unittest
from pathlib import Path

import specs

ROOT = Path(__file__).resolve().parents[1]
IMPORT = ROOT / 'imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-gmw-b5000ss-2-casio-archive-2026-11-30.json'


class GmwB5000ssArchiveTests(unittest.TestCase):
    def test_exact_model_fields_and_archive_provenance(self):
        records = specs.load(IMPORT)
        self.assertEqual([row['id'] for row in records], ['GMW-B5000SS-2'])
        record = records[0]
        specs.validate(record)
        self.assertEqual(record['specs']['dimensions_mm']['value'], {'length': 49.3, 'width': 43.2, 'thickness': 13})
        self.assertEqual(record['specs']['weight_g']['value'], 167)
        self.assertEqual(record['specs']['module_id']['value'], '3539')
        for fact in record['specs'].values():
            for source in fact['sources']:
                specs.validate_archive_source(source)
                self.assertEqual(source['archive_timestamp'], '20241128205659')
                self.assertEqual(source['displayed_model'], 'GMW-B5000SS-2')

    def test_regional_identifier_remains_separate(self):
        catalog = specs.load(ROOT / 'data/catalog.json')
        self.assertIn('GMW-B5000SS-2', catalog['models'])
        self.assertIn('GMWB5000SS-2D', catalog['models'])
        regional = catalog['models']['GMWB5000SS-2D']['specs']
        self.assertNotIn('dimensions_mm', regional)
        self.assertNotIn('weight_g', regional)
        self.assertNotIn('module_id', regional)

    def test_archive_original_domain_is_pinned(self):
        source = specs.load(IMPORT)[0]['specs']['dimensions_mm']['sources'][0]
        bad = copy.deepcopy(source)
        for field in ('url', 'original_url'):
            bad[field] = bad[field].replace('www.casio.com', 'www.casio.com.evil.example')
        with self.assertRaises(ValueError):
            specs.validate_archive_source(bad)


if __name__ == '__main__':
    unittest.main()
