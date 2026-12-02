import unittest,json
from pathlib import Path
import rangeman3410_import as importer,catalog,specs
ROOT=Path(__file__).resolve().parents[1]
class Rangeman3410Tests(unittest.TestCase):
 def test_reproducible_and_provenance_bound(self):
  for name,text in importer.artifacts(ROOT).items():self.assertEqual((ROOT/name).read_text(),text)
  records,data=importer.payload(ROOT);catalog.validate_user_evidence(ROOT,records);self.assertEqual(len(data['variants']),31);self.assertEqual(len(set(data['watch_identifiers'])),len(data['watch_identifiers']));self.assertTrue(all(r['specs'].keys()=={importer.FIELD} for r in records))
 def test_module_does_not_own_exterior_and_private_issue_is_pending(self):
  c=specs.load(ROOT/'data/catalog.json');m=c['modules']['3410']['specs'];self.assertEqual(m['battery_cell']['value']['type'],'CTL1616');self.assertEqual(m['supplied_module_specifications']['value']['shared_manual_memory']['capacity_total'],40)
  for field in ['weight_g','dimensions_mm','band_material','case_material','glass','display_polarity','water_resistance_rating']:self.assertNotIn(field,m)
  fsd=c['models']['GW-9400FSD-4']['specs'];self.assertNotIn('dimensions_mm',fsd);self.assertEqual(fsd['module_id']['status'],'pending_review')
 def test_dates_and_unknowns_are_not_fabricated(self):
  n=specs.load(ROOT/importer.REFERENCE);r=next(r for r in n['variants'] if r['model']=='GW-9430EJ-9JR');self.assertEqual(r['release_date'],'2013-11-15');self.assertEqual(r['original_japan_price']['tax_included'],54600)
  for row in n['variants']:self.assertEqual(len(row['release_date']),{'year':4,'month':7,'day':10}[row['release_date_precision']]);self.assertTrue(all(not a.endswith('1BJR') for a in row['aliases']))
  self.assertFalse(any(r['model'].startswith('GW-9409') for r in n['variants']));self.assertTrue(any(x.get('http_status')==200 for x in n['archive_evidence']))
