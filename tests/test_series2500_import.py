import copy
import unittest
from pathlib import Path
import catalog,specs,series2500_import as importer
ROOT=Path(__file__).resolve().parents[1]
ROSTER={'GAC-2500-1A','GAC-2500-3A','GAC-2500-7A','GAC-2500-9A','GMC-2500-1A','GMC-2500-1A8','GMC-2500G-9A','GMC-2500D-1A','GMC-2500D-1A2'}

class Series2500ImportTests(unittest.TestCase):
 def test_reproducible_exact_evidence_and_eighteen_lookup_references(self):
  for name,text in importer.artifacts(ROOT).items():self.assertEqual((ROOT/name).read_text(),text)
  records,data=importer.payload(ROOT);catalog.validate_user_evidence(ROOT,records)
  self.assertEqual({row['model'] for row in data['variants']},ROSTER);self.assertEqual(len(data['watch_identifiers']),18);self.assertEqual(len(set(data['watch_identifiers'])),18);self.assertEqual(len(data['aliases']),9)
  for row in data['variants']:
   self.assertEqual(row['family_key'],row['model'].split('-')[0]);self.assertEqual(row['module_id'],'5757');self.assertEqual(row['aliases'],[row['model']+'JF']);self.assertEqual(''.join(row['prefix_tokens']),row['model'].replace('-',''));self.assertEqual(''.join(row['jdm_prefix_tokens']),(row['model']+'JF').replace('-',''))
  self.assertTrue(all(r['id']=='5757' for r in records if r['kind']=='module'))

 def test_model_physical_exceptions_prices_and_month_precision_are_not_inherited(self):
  notes=specs.load(ROOT/importer.REFERENCE);rows={r['model']:r for r in notes['variants']};c=specs.load(ROOT/'data/catalog.json')
  for identifier,row in rows.items():
   gac=identifier.startswith('GAC');bracelet=identifier.startswith('GMC-2500D');weight=47 if gac else 138 if bracelet else 68
   self.assertEqual(c['models'][identifier]['specs']['weight_g']['value'],weight);self.assertEqual(row['wrist_range_mm'],[150,205] if bracelet else [145,215]);self.assertEqual(row['release_japan'],'2026-11');self.assertEqual(row['release_precision'],'month');self.assertEqual(row['announcement_date'],'2026-10-22')
   self.assertEqual(row['dimensions_mm'],{'length':46.7,'width':44.5,'thickness':12.7} if gac else {'length':46.7,'width':43.8,'thickness':12.9});self.assertEqual(row['price_us']['currency'],'USD');self.assertEqual(row['price_japan']['currency'],'JPY');self.assertIs(row['price_japan']['tax_included'],True)
   self.assertEqual(row['price_us']['amount'],145 if gac else 350 if bracelet else 300 if identifier=='GMC-2500G-9A' else 280);self.assertEqual(row['price_japan']['amount'],20900 if gac else 49500 if bracelet else 39600 if identifier=='GMC-2500G-9A' else 37400)
   if bracelet:self.assertIn('Stainless steel',row['band_material']);self.assertIn('Resin',row['case_bezel_material'])
   else:self.assertIn('resin',row['band_material'].lower())
  self.assertEqual(rows['GMC-2500D-1A2']['colorway'],'1A2');self.assertEqual(rows['GMC-2500-1A8']['colorway'],'1A8');self.assertEqual(rows['GAC-2500-9A']['dial_color'],'Yellow');self.assertEqual(rows['GMC-2500G-9A']['dial_color'],'Gold')

 def test_existing_master_count_and_module_physical_separation_remain_correct(self):
  n=specs.load(ROOT/'research/supplied-2026-master-corrections-2026-11-17.json');self.assertEqual(len([r for r in n['models'] if r['model'] not in {'WS-1900H-1AV','WS-1900H-2AV','WS-1900H-3AV'}]),specs.load(ROOT/'research/supplied-novdec2026-2026-12-08.json')['reconciliation']['resulting_master_records']);self.assertEqual({r['model'] for r in n['models'] if r['model'] in ROSTER},ROSTER);self.assertFalse(any(r['model'].endswith('JF') and r['model'][:-2] in ROSTER for r in n['models']))
  c=specs.load(ROOT/'data/catalog.json');s=c['modules']['5757']['specs'];self.assertEqual(s['battery_cell']['value'],'CR1025');self.assertEqual(s['battery_runtime']['value']['normal_battery_life_years'],2);self.assertNotIn('seconds_sleep_battery_life_years',s['battery_runtime']['value']);notes=specs.load(ROOT/importer.REFERENCE);self.assertEqual(notes['module_evidence']['supplied_launch_battery_extension_claim']['claimed_years'],5);self.assertIn('not independently confirmed',notes['module_evidence']['supplied_launch_battery_extension_claim']['verification_status']);self.assertEqual(s['stopwatch']['value']['resolution_seconds'],1);self.assertEqual(s['stopwatch']['value']['max_display'],'29:59');self.assertEqual(s['stopwatch']['value']['max_display_seconds'],1799)
  for field in ['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','wrist_range_mm']:self.assertNotIn(field,s)
  self.assertNotIn('timer',s)
  if 'alarm_count' in s:self.assertEqual(s['alarm_count']['value'],0)
  records,data=importer.payload(ROOT);self.assertNotIn('GAC-2500D',data['watch_identifiers']);self.assertNotIn('GMC-2500G-1A',data['watch_identifiers']);self.assertFalse(any(id.startswith(('GAC2500','GMC2500')) for id in data['watch_identifiers']))

 def test_verified_fields_are_retained_and_superseded_module_claims_have_history(self):
  records,data=importer.payload(ROOT);c={'models':{},'modules':{},'report':{}}
  for record in records:c['modules' if record['kind']=='module' else 'models'][record['id']]={'id':record['id'],'specs':{k:{**copy.deepcopy(f),'status':'pending_review'} for k,f in record['specs'].items()}}
  sentinel={'value':999,'status':'verified','sources':[]};c['models']['GMC-2500D-1A2']['specs']['weight_g']=copy.deepcopy(sentinel);prior={'value':{'resolution_seconds':0.1,'max_display':'unresolved old claim'},'status':'pending_review','sources':[]};c['modules']['5757']['specs']['stopwatch']=copy.deepcopy(prior)
  importer.apply_to_catalog(c,ROOT);self.assertEqual(c['models']['GMC-2500D-1A2']['specs']['weight_g'],sentinel);self.assertEqual(c['modules']['5757']['specs']['stopwatch']['value']['max_display'],'29:59');history=c['report']['series2500_update']['superseded_or_retained'];self.assertTrue(any(h['id']=='GMC-2500D-1A2' and h['field']=='weight_g' and h.get('retained_verified') for h in history));self.assertTrue(any(h['id']=='5757' and h['field']=='stopwatch' and h.get('superseded_fact')==prior for h in history))
