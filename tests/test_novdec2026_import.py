import copy
import unittest
from pathlib import Path
import catalog, specs, novdec2026_import as importer
ROOT=Path(__file__).resolve().parents[1]

class NovDec2026ImportTests(unittest.TestCase):
 def test_reproducible_provenance_and_complete_exact_inventory(self):
  for name,text in importer.artifacts(ROOT).items():self.assertEqual((ROOT/name).read_text(),text)
  records,data=importer.payload(ROOT);catalog.validate_user_evidence(ROOT,records)
  self.assertEqual(len(data['variants']),31);self.assertEqual(len(set(data['physical_model_ids'])),31);self.assertEqual(len(data['status_updates']),2);self.assertEqual(len(data['watch_identifiers']),len(set(data['watch_identifiers'])))
  for row in data['variants']:
   self.assertEqual(''.join(p['code'] for p in row['reference_parts']),row['model'].replace('-',''));self.assertEqual(''.join(p['code'] for p in row['source_reference_parts']),row['source_model'].replace('-',''));self.assertTrue(row['module_number']);self.assertTrue(row['field_evidence']['module_number']);self.assertTrue(all(data['category_resolutions'][id]=='watch' for id in [row['model'],*row['aliases']]))
  self.assertEqual({u['kind'] for u in data['updates']},{'model'});self.assertFalse(any(u['fact']['value'] is None for u in data['updates']))

 def test_reconciliation_counts_new_physical_identities_once_and_retains_previous_research(self):
  _,data=importer.payload(ROOT);r=data['reconciliation'];master=specs.load(ROOT/importer.MASTER);ids=[row['model'] for row in master['models']]
  self.assertEqual(r['packet_candidate_count'],31);self.assertEqual(r['new_canonical_models']+r['existing_canonical_models'],31);self.assertEqual(r['new_canonical_models'],len(r['new_models']));self.assertEqual(r['existing_canonical_models'],len(r['existing_models']));self.assertEqual(r['resulting_master_records'],r['baseline_master_records']+r['new_canonical_models']);self.assertEqual(len(ids),r['resulting_master_records']+3);self.assertEqual(set(ids[r['resulting_master_records']:]),{'WS-1900H-1AV','WS-1900H-2AV','WS-1900H-3AV'});self.assertEqual(len(set(ids)),len(ids));self.assertEqual(set(r['existing_models']),{'GWR-B3000SC-1AJR','GW-B5600CDF-4','GA-B2100CDF-2A'});self.assertNotIn('GWR-B3000SC-1A',ids)
  for id in ['CRW-002G-9A',*r['existing_models'],*r['status_update_models']]:self.assertEqual(ids.count(id),1)
  by_id={row['model']:row for row in master['models']};self.assertEqual(str(by_id['GWR-B3000SC-1AJR']['module_number']),'5756');self.assertEqual(by_id['GWR-B3000SC-1AJR']['model_specific_measurements']['weight_g'],104);self.assertEqual(by_id['GW-B5600CDF-4']['model_specific_measurements']['weight_g'],53);self.assertEqual(by_id['GA-B2100CDF-2A']['model_specific_measurements']['weight_g'],52)
  changes=[e for e in master['dated_field_changes'] if e.get('date')==data['received'] and e.get('field') in {'novdec_regional_observation','novdec_existing_record_status'}];self.assertEqual(len(changes),33);self.assertEqual({e['model'] for e in changes},set(data['physical_model_ids'])|set(r['status_update_models']));self.assertEqual(sum(e['previous_value'] is None for e in changes),r['new_canonical_models']);self.assertTrue(all(e.get('source_document_sha256') for e in changes))

 def test_exact_manufacturer_measurements_distinguish_straps_and_do_not_fill_module_exteriors(self):
  _,data=importer.payload(ROOT);c=specs.load(ROOT/'data/catalog.json')
  for row in data['variants']:
   identifier=row['model'];s=c['models'][identifier]['specs'];checked=row['checked_fields'];self.assertEqual(s['module_id']['value'],str(row['module_number']));self.assertEqual(s['weight_g']['value'],checked['weight_g']);self.assertGreater(checked['weight_g'],0);self.assertEqual(s['dimensions_mm']['value'],checked['dimensions_mm']);self.assertTrue(all(v>0 for v in checked['dimensions_mm'].values()))
   for field in ['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating']:self.assertNotIn(field,c['modules'].get(str(row['module_number']),{}).get('specs',{}))
   for field in checked:self.assertTrue(row['field_evidence'].get(field),identifier+'/'+field)
  for identifier,weight in [('AMW-910-1AV',105),('AMW-910D-1AV',166),('AMW-920D-1AV',125),('AMW-920L-1AV',69)]:self.assertEqual(c['models'][identifier]['specs']['weight_g']['value'],weight)
  self.assertIn('Leather',c['models']['AMW-920L-1AV']['specs']['band_material']['value'])

 def test_dates_preserve_postponement_future_release_and_earlier_regional_observations(self):
  _,data=importer.payload(ROOT);rows={r['model']:r for r in data['variants']};updates={r['model']:r for r in data['status_updates']};h=updates['MRG-B2100HR-1AJR']
  self.assertEqual(h['scheduled_release_date'],'2026-12-11');self.assertGreater(h['scheduled_release_date'],data['received']);self.assertIs(h['future_as_of_cutoff'],True);self.assertEqual(h['prior_release_status'],'announced_launch_postponed');self.assertEqual(h['release_status_research_2026_12_08'],'scheduled_after_postponement');self.assertTrue(any(e['status']=='announced_launch_postponed' for e in h['postponement_history']))
  b=updates['MRG-B5000SA-2JR'];self.assertTrue(any(e.get('market')=='Japan' and e.get('release_month')=='2026-12' for e in b['regional_evidence']));self.assertTrue(any(e.get('announced_date')=='2026-11-10' for e in b['regional_evidence']));self.assertTrue(any(e.get('announced_date')=='2026-11-29' for e in b['regional_evidence']))
  for id in ['AQ-240E-1A','AQ-240E-2A2','EFR-109D-2A','EFR-109D-3A']:self.assertTrue(any(e.get('observed_month')=='2026-10' for e in rows[id]['regional_evidence']),id)
  self.assertIn('pending',rows['GM-5600HT26-1']['release_status_research_2026_12_08']);self.assertIn('preorders',rows['DW-5600CLOT26-2']['release_status_research_2026_12_08']);self.assertFalse(any(u['field']=='release_date' for u in data['updates']))

 def test_guarded_import_keeps_verified_facts_and_full_superseded_pending_history(self):
  records,data=importer.payload(ROOT);c={'models':{},'modules':{'9998':{'id':'9998','specs':{'battery_cell':{'value':'prior','status':'verified','sources':[]}}}},'report':{}}
  for record in records:c['models'][record['id']]={'id':record['id'],'specs':{k:{**copy.deepcopy(f),'status':'pending_review'} for k,f in record['specs'].items()}}
  a,b=[row['model'] for row in data['variants'][:2]];sentinel={'value':999,'status':'verified','sources':[]};prior={'value':'Previous pending family','status':'pending_review','sources':[]};c['models'][a]['specs']['weight_g']=copy.deepcopy(sentinel);c['models'][b]['specs']['series']=copy.deepcopy(prior);modules=copy.deepcopy(c['modules']);importer.apply_to_catalog(c,ROOT)
  self.assertEqual(c['models'][a]['specs']['weight_g'],sentinel);self.assertEqual(c['modules'],modules);history=c['report']['novdec2026_update']['superseded_or_retained'];self.assertTrue(any(h['id']==a and h['field']=='weight_g' and h.get('retained_verified') for h in history));self.assertTrue(any(h['id']==b and h['field']=='series' and h.get('superseded_fact')==prior for h in history));before=copy.deepcopy(c['models']);prior_history=copy.deepcopy(history);importer.apply_to_catalog(c,ROOT);self.assertEqual(c['models'],before);self.assertEqual(c['report']['novdec2026_update']['superseded_or_retained'],prior_history)

 def test_ambiguous_fitted_modules_and_prior_aliases_are_not_silently_erased(self):
  records,data=importer.payload(ROOT);c={'models':{},'modules':{},'report':{}}
  for record in records:c['models'][record['id']]={'id':record['id'],'specs':{k:{**copy.deepcopy(f),'status':'pending_review'} for k,f in record['specs'].items()}}
  row=data['variants'][0];target=c['models'][row['model']]['specs'];candidates={'value':['9991','9992'],'status':'pending_review','sources':[]};target['module_candidates']=copy.deepcopy(candidates);target.pop('module_id',None);target['supplied_aliases']={'value':['GBM-2100LXB-1A2ER'],'status':'pending_review','sources':[]};importer.apply_to_catalog(c,ROOT);self.assertEqual(target['module_candidates'],candidates);self.assertNotIn('module_id',target);self.assertEqual(target['supplied_aliases']['value'],['GBM-2100LXB-1A2ER',*row['aliases']]);self.assertTrue(any(h['id']==row['model'] and h['field']=='module_id' and h.get('retained_ambiguous') for h in c['report']['novdec2026_update']['superseded_or_retained']))

 def test_december9_uk_stock_is_dated_separately_without_releasing_japan_or_creating_an_er_watch(self):
  _,data=importer.payload(ROOT);row=next(r for r in data['variants'] if r['model']=='GWR-B3000SC-1AJR');observation=row['latest_availability_observation'];self.assertEqual(observation['market'],'United Kingdom');self.assertEqual(observation['checked_on'],'2026-12-09');self.assertEqual(observation['status'],'officially_available');self.assertIn('InStock',observation['offer_availability']);self.assertEqual(observation['price']['currency'],'GBP');self.assertEqual(float(observation['price']['amount']),920);self.assertIn('japan_still_scheduled',row['release_status_research_2026_12_08']);self.assertIn('GWR-B3000SC-1AER',row['aliases']);self.assertEqual(data['aliases']['GWR-B3000SC-1AER'],row['model']);master=specs.load(ROOT/importer.MASTER);self.assertNotIn('GWR-B3000SC-1AER',[r['model'] for r in master['models']]);events=[e for e in master['dated_field_changes'] if e.get('field')=='regional_availability_uk_2026_12_09'];self.assertEqual(len(events),1);self.assertEqual(events[0]['model'],row['model']);self.assertEqual(events[0]['date'],'2026-12-09')

 def test_existing_richer_physical_research_survives_shorter_current_product_labels(self):
  records,data=importer.payload(ROOT);c={'models':{},'modules':{},'report':{}}
  for record in records:c['models'][record['id']]={'id':record['id'],'specs':{k:{**copy.deepcopy(f),'status':'pending_review'} for k,f in record['specs'].items()}}
  prior_rows=[('GWR-B3000SC-1AJR','band_material','Kevlar / nylon / metal-fiber cloth band'),('GWR-B3000SC-1AJR','glass','Sapphire crystal with anti-reflective coating'),('GW-B5600CDF-4','case_material','Resin case; bio-based resin bezel'),('GA-B2100CDF-2A','case_material','Carbon Core Guard case; bio-based resin bezel')];old={}
  for id,field,value in prior_rows:old[(id,field)]={'value':value,'status':'pending_review','sources':[],'uncertainty':'Earlier exact-model scoped research'};c['models'][id]['specs'][field]=copy.deepcopy(old[(id,field)])
  importer.apply_to_catalog(c,ROOT);rows={r['model']:r for r in data['variants']}
  for id,field,_ in prior_rows:
   self.assertEqual(c['models'][id]['specs'][field],old[(id,field)]);history=next(h for h in c['report']['novdec2026_update']['superseded_or_retained'] if h['id']==id and h['field']==field and h.get('retained_prior_detail'));self.assertEqual(history['incoming']['value'],rows[id]['checked_fields'][field]);self.assertEqual(history['retained_fact'],old[(id,field)])
