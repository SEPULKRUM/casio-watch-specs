import unittest

import legacy_square_support_archive_import as importer
import specs


class LegacySquareSupportArchiveImportTests(unittest.TestCase):
    def test_only_exact_module_associations_are_imported(self):
        records = {row['id']: row for row in importer.build()}
        self.assertEqual(set(records), {'GW-M5610MD-2', 'GW-M5610MD-9'})
        for row in records.values():
            self.assertEqual(set(row['specs']), {'module_id'})
            self.assertEqual(row['specs']['module_id']['value'], '3159')

    def test_every_fact_uses_a_timestamped_exact_model_archive(self):
        for row in importer.build():
            source = row['specs']['module_id']['sources'][0]
            self.assertEqual(source['displayed_model'].removesuffix('JF'), row['id'])
            self.assertIn('/3159/qw3159_JA.pdf', source['locator'])
            specs.validate_archive_source(source)

    def test_physical_fields_remain_unclaimed(self):
        prohibited = {
            'dimensions_mm', 'weight_g', 'case_material', 'band_material',
            'glass', 'water_resistance_rating', 'water_resistance_bar',
            'color', 'release_date'
        }
        for row in importer.build():
            self.assertTrue(prohibited.isdisjoint(row['specs']))


if __name__ == '__main__':
    unittest.main()
