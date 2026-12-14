import unittest

import priority_square_archive_import as importer
import specs


class PrioritySquareArchiveImportTests(unittest.TestCase):
    def test_exact_models_keep_their_own_physical_values(self):
        records = {row['id']: row for row in importer.build()}
        self.assertEqual(set(records), {
            'GW-M5610U-1B', 'GW-M5610U-1C', 'GW-M5610U-2',
            'GW-M5610UBC-1', 'GW-5000HS-1', 'GW-5000HS-7'
        })
        self.assertEqual(records['GW-M5610UBC-1']['specs']['weight_g']['value'], 102)
        self.assertEqual(records['GW-M5610UBC-1']['specs']['band_material']['value'], 'Composite band (metal/resin)')
        self.assertEqual(records['GW-5000HS-1']['specs']['case_material']['value'], 'Stainless steel / resin (biomass plastic)')
        self.assertEqual(records['GW-5000HS-7']['specs']['weight_g']['value'], 74)

    def test_every_fact_uses_a_timestamped_exact_model_archive(self):
        for row in importer.build():
            for fact in row['specs'].values():
                source = fact['sources'][0]
                self.assertEqual(source['displayed_model'].removesuffix('JF'), row['id'])
                specs.validate_archive_source(source)


if __name__ == '__main__':
    unittest.main()
