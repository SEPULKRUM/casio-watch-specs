import unittest

import legacy_square_archive_import as importer
import specs


FIELDS = {
    'dimensions_mm', 'weight_g', 'case_material', 'band_material',
    'glass', 'water_resistance_rating', 'water_resistance_bar', 'module_id'
}


class LegacySquareArchiveImportTests(unittest.TestCase):
    def test_exact_models_keep_their_own_physical_values(self):
        records = {row['id']: row for row in importer.build()}
        self.assertEqual(set(records), {
            'GW-M5610-1B', 'GW-M5610BA-1', 'GW-M5610BC-1',
            'GW-M5610MD-7', 'GW-M5610NV-2', 'GW-M5610R-1',
            'GW-M5610RB-4'
        })
        self.assertTrue(all(set(row['specs']) == FIELDS for row in records.values()))
        self.assertEqual(records['GW-M5610BC-1']['specs']['weight_g']['value'], 101.3)
        self.assertEqual(
            records['GW-M5610BC-1']['specs']['band_material']['value'],
            'Composite band (metal/resin)'
        )
        self.assertEqual(records['GW-M5610MD-7']['specs']['weight_g']['value'], 52)
        self.assertEqual(records['GW-M5610NV-2']['specs']['weight_g']['value'], 51.7)

    def test_every_fact_uses_a_timestamped_exact_model_archive(self):
        for row in importer.build():
            for fact in row['specs'].values():
                source = fact['sources'][0]
                self.assertEqual(source['displayed_model'].removesuffix('JF'), row['id'])
                specs.validate_archive_source(source)

    def test_normalized_values_are_english_and_no_color_or_release_is_inferred(self):
        for row in importer.build():
            self.assertNotIn('color', row['specs'])
            self.assertNotIn('release_date', row['specs'])
            self.assertEqual(row['specs']['water_resistance_rating']['value'], '20 bar')
            self.assertEqual(row['specs']['glass']['value'], 'Mineral glass')


if __name__ == '__main__':
    unittest.main()
