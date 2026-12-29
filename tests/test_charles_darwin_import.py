import copy
import unittest
from pathlib import Path
import catalog,specs,charles_darwin_import as importer
ROOT=Path(__file__).resolve().parents[1]

class CharlesDarwinImportTests(unittest.TestCase):
 def test_reproducible_provenance_bound_inventory_and_aliases(self):
  for name,text in importer.artifacts(ROOT).items():self.assertEqual((ROOT/name).read_text(),text)
  records,data=importer.payload(ROOT);catalog.validate_user_evidence(ROOT,records)
  self.assertTrue(all(u['kind']=='model' for u in data['updates']),'Module-function scalars must not be overwritten by collaboration evidence');self.assertEqual(len(data['variants']),15);self.assertEqual(len(data['aliases']),9);self.assertEqual(len(data['watch_identifiers']),24);self.assertEqual(len(set(data['watch_identifiers'])),24)
  self.assertEqual(data['counts']['confirmed_collaboration_subtotal'],14);self.assertEqual(data['counts']['candidate_collaboration_subtotal'],1)
  self.assertEqual(set(data['models_2026']),{'GW-B5600CDF-4','GA-B2100CDF-2A'})
  self.assertTrue(all(r['specs'].keys()=={importer.FIELD} for r in records))
  for row in data['variants']:
   self.assertEqual(''.join(row['prefix_tokens']),row['model'].replace('-',''))
   if row['aliases']:self.assertEqual(''.join(row['jdm_prefix_tokens']),row['aliases'][0].replace('-',''))
   self.assertTrue(all(data['category_resolutions'][id]=='watch' for id in [row['model'],*row['aliases']]))

 def test_legacy_unknowns_and_raysman_candidate_are_not_modern_inheritance(self):
  records,data=importer.payload(ROOT);c=specs.load(ROOT/'data/catalog.json')
  for row in data['variants']:
   if row['year']!=1999:continue
   for field in ['dimensions_mm','weight_g','case_material','band_material','glass']:
    self.assertIsNone(row['watch_specifications'][field]);self.assertNotIn(field,c['models'][row['model']]['specs'])
   self.assertNotEqual(c['models'][row['model']]['specs'].get('module_id',{}).get('value'),'5416')
  candidate=c['models']['DW-9350DJ-2T']['specs'];self.assertNotIn('module_id',candidate);self.assertEqual(candidate['reported_module_claim']['value']['reported_module'],'1584');self.assertIn('candidate',candidate[importer.FIELD]['value']['verification_status'])
  self.assertNotIn('AW-9350DJ-2T',data['watch_identifiers']);self.assertNotIn('1584',{r['id'] for r in records if r['kind']=='module'})

 def test_watch_exteriors_stay_on_exact_variants_and_specimen_country_is_not_global(self):
  notes=specs.load(ROOT/importer.REFERENCE);rows={r['model']:r for r in notes['variants']};c=specs.load(ROOT/'data/catalog.json')
  self.assertEqual(rows['GW-B5600CD-1A2']['watch_specifications']['case_material'],'Bio-based resin');self.assertEqual(rows['GW-B5600CDF-4']['watch_specifications']['case_material'],'Resin')
  self.assertEqual(rows['GW-B5600CDF-4']['watch_specifications']['bezel_material'],'Bio-based resin');self.assertIn('specimen only',rows['GW-B5600CDF-4']['country_of_manufacture']);self.assertIsNone(rows['GA-B2100CDF-2A']['country_of_manufacture'])
  for module in ['380','3540','5689']:
   for field in ['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','display_polarity']:self.assertNotIn(field,c['modules'][module]['specs'])
  self.assertNotIn('display_polarity',c['models']['GW-B5600CDF-4']['specs']);self.assertIsNone(rows['GW-B5600CDF-4']['watch_specifications']['lcd_technology'])

 def test_only_two_2026_rows_and_guarded_corrections_preserve_verified_values(self):
  n=specs.load(ROOT/'research/supplied-2026-master-corrections-2026-11-17.json');records,data=importer.payload(ROOT);scope=set(data['watch_identifiers'])
  self.assertEqual(len([r for r in n['models'] if r['model'] not in {'WS-1900H-1AV','WS-1900H-2AV','WS-1900H-3AV'}]),specs.load(ROOT/'research/supplied-novdec2026-2026-12-08.json')['reconciliation']['resulting_master_records']);self.assertEqual({r['model'] for r in n['models'] if r['model'] in scope},{'GW-B5600CDF-4','GA-B2100CDF-2A'})
  c={'models':{},'modules':{},'report':{}}
  for record in records:c['modules' if record['kind']=='module' else 'models'][record['id']]={'id':record['id'],'specs':{k:{**copy.deepcopy(f),'status':'pending_review'} for k,f in record['specs'].items()}}
  sentinel={'value':777,'status':'verified','sources':[]};c['models']['GW-B5600CDF-4']['specs']['weight_g']=copy.deepcopy(sentinel)
  for module,city in [('3540',39),('5689',38)]:c['modules'][module]['specs']['world_time_cities']={'value':city,'status':'verified','sources':[]}
  importer.apply_to_catalog(c,ROOT);self.assertEqual(c['models']['GW-B5600CDF-4']['specs']['weight_g'],sentinel);self.assertEqual(c['modules']['3540']['specs']['world_time_cities']['value'],39);self.assertEqual(c['modules']['5689']['specs']['world_time_cities']['value'],38)
  self.assertTrue(any(h['id']=='GW-B5600CDF-4' and h['field']=='weight_g' and h.get('retained_verified') for h in c['report']['charles_darwin_update']['superseded_or_retained']))
