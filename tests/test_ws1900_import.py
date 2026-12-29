import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import catalog
import specs
import ws1900_import as importer

ROOT = Path(__file__).resolve().parents[1]
MODELS = {'WS-1900H-1AV', 'WS-1900H-2AV', 'WS-1900H-3AV'}
CONTEXT = {'WS-1300H-1AV', 'WS-1400H-1AV', 'AE-1200WH-1AV',
           'AE-1200WHD-1AV', 'W-89HB-5AV', 'W-89HL-2AV'}
BASELINE_MODELS_SHA256 = 'c00eb1031a028507e350651331d9c14016940a1c87f2fb36aed2c2261de50293'
BASELINE_EVENTS_SHA256 = 'b79acc5a60b05c3decb6abaf3eeb8a91d14ad1d6586b4549cdb4a79f6bbd29ed'


class Ws1900ImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = specs.load(ROOT / importer.REFERENCE)
        cls.records, cls.data = importer.payload(ROOT)
        cls.catalog = specs.load(ROOT / 'data/catalog.json')
        cls.updates = {(row['kind'], row['id'], row['field']): row['fact']
                       for row in cls.data['updates']}

    def test_reproducible_exact_inventory_and_bound_supplied_evidence(self):
        for name, content in importer.artifacts(ROOT).items():
            self.assertEqual((ROOT / name).read_text(), content, name)
        catalog.validate_user_evidence(ROOT, self.records)
        self.assertEqual(self.data['source_sha256'], specs.digest(self.notes))
        self.assertEqual(self.data['source_file_sha256'], hashlib.sha256((ROOT / importer.REFERENCE).read_bytes()).hexdigest())
        self.assertEqual(set(self.data['physical_model_ids']), MODELS)
        self.assertEqual({row['model'] for row in self.data['variants']}, MODELS)
        self.assertEqual({row['model'] for row in self.data['context_examples']}, CONTEXT)
        expected = MODELS | CONTEXT | set(self.data['aliases'])
        self.assertEqual(set(self.data['watch_identifiers']), expected)
        self.assertEqual(len(self.data['watch_identifiers']), len(expected))
        self.assertEqual(self.data['category_resolutions'], dict.fromkeys(expected, 'watch'))
        self.assertTrue(all(set(row['specs']) == {importer.FIELD} for row in self.records))
        for row in self.records:
            specs.validate(row)
        self.assertFalse(any(row['id'].startswith('MODULE:') for row in self.records))

    def test_three_complete_watch_records_preserve_construction_and_unverified_details(self):
        for row in self.data['variants']:
            identifier = row['model']
            checked = row['checked_fields']
            self.assertIn('Standard', row['family'])
            self.assertNotIn('G-SHOCK', row['family'])
            self.assertEqual(checked['dimensions_mm'], {'length': 54.9, 'width': 47.3, 'thickness': 14.3})
            self.assertEqual(checked['weight_g'], 60)
            self.assertEqual(checked['case_material'], 'Resin / Aluminum', 'The combined manufacturer field must remain verbatim')
            self.assertRegex(checked['band_material'], r'(?i)resin')
            self.assertRegex(checked['glass'], r'(?i)resin')
            self.assertEqual(checked['water_resistance_m'], 100)
            self.assertEqual(checked['water_resistance_bar'], 10)
            self.assertNotRegex(checked['water_resistance_rating'], r'(?i)ISO|certified')
            self.assertEqual(''.join(part['component'] for part in row['model_code_breakdown']), identifier.replace('-', ''))
            for field in checked:
                if checked[field] is not None:
                    self.assertTrue(row['field_evidence'].get(field), identifier + '/' + field)
            active = self.catalog['models'][identifier]['specs']
            self.assertEqual(active['dimensions_mm']['value'], checked['dimensions_mm'])
            self.assertEqual(active['weight_g']['value'], 60)
            for field in ('lug_width_mm', 'lcd_technology', 'bezel_clicks', 'bezel_rotation_direction', 'manufacturing_plant'):
                self.assertNotIn(field, active)
            self.assertTrue(row['unverified_details'])
            self.assertEqual(urlsplit(row['official_product_url']).hostname, 'www.casio.com')
            self.assertIn('/product.' + identifier + '/', row['official_product_url'])
            self.assertNotIn('release_date', active)
        for row, bezel, accent in zip(self.data['variants'], ('Black', 'Blue', 'Green'), ('Blue/cyan', 'Yellow', 'Orange')):
            visual = row['details']['visual_observations']
            self.assertEqual(visual['bezel_color'], bezel)
            self.assertEqual(visual['printed_dial_accent'], accent)
            self.assertEqual(visual['status'], 'official_image_visual_observation')
            self.assertEqual(row['details']['component_assignment_status'], 'primary_combined_with_secondary_component_report')
            self.assertEqual(row['details']['manufacturer_case_bezel_material'], 'Resin / Aluminum')

    def test_confirmed_product_module_associations_do_not_erase_original_secondary_claim(self):
        for row in self.data['variants']:
            association = row['module_association']
            self.assertEqual(str(association['module_number']), '3598')
            self.assertEqual(association['status'], 'pending_review')
            self.assertTrue(association['primary_association_confirmed'])
            self.assertTrue(association['proof_source_ids'])
            self.assertTrue(row['original_module_claim'])
            self.assertRegex(json.dumps(row['original_module_claim']), r'(?i)secondary|retailer|pending')
            active = self.catalog['models'][row['model']]['specs']['module_id']
            self.assertEqual(active['value'], '3598')
            self.assertEqual(active['status'], 'pending_review', 'A newly checked observation is not compiler verification')
            urls = [source.get('url', '') for source in active['sources']]
            self.assertTrue(any('/product.' + row['model'] + '/' in url for url in urls))
            for source_id in association['proof_source_ids']:
                source = self.data['sources'][source_id]
                self.assertEqual(urlsplit(source.get('original_url', source['url'])).hostname, 'www.casio.com')
                self.assertIn('/product.' + row['model'] + '/', source.get('original_url', source['url']))
                self.assertEqual(source['observed_model_reference'], row['model'])
                self.assertEqual(str(source['observed_module_number']), '3598')
                self.assertEqual(source['http_status'], 200)
                self.assertRegex(source['snapshot_sha256'], r'^[a-f0-9]{64}$')
                self.assertEqual(source['archive_status'], 'no_capture_found')
            self.assertEqual(association['proof_kind'], 'exact_live_product_metadata')
            self.assertIsNone(association['manual_url'])
        self.assertFalse(self.data['module_profiles']['3598']['manual_confirmed'])
        module = self.catalog['modules']['3598']['specs']
        self.assertFalse(importer.PHYSICAL_FIELDS & module.keys())
        self.assertEqual(module['battery_cell']['value'], 'CR2032')
        self.assertEqual(module['battery_runtime']['value']['years_approx'], 10)
        self.assertEqual(module['accuracy_seconds_per_month']['value'], 30)
        for field in ('stopwatch', 'timer', 'battery_cell', 'battery_runtime', 'calendar'):
            self.assertFalse(any(kind == 'model' and name == field for kind, _, name in self.updates), field)
        self.assertEqual(module['stopwatch']['value']['resolution_seconds'], .01)
        self.assertEqual(module['stopwatch']['value']['measuring_capacity'], '23:59:59.99')
        self.assertEqual(module['timer']['value']['measurement_unit_seconds'], 1)
        self.assertEqual(module['timer']['value']['minimum_setting_minutes'], 1)
        self.assertEqual(module['timer']['value']['range_hours'], 24)
        self.assertTrue(module['timer']['value']['auto_repeat'])
        self.assertEqual(module['alarm_count']['value'], 3)
        self.assertEqual(module['illumination']['value']['selectable_duration_seconds'], [1.5, 3])
        self.assertEqual(module['calendar']['value']['end_year'], 2099)
        self.assertTrue(module['supplied_module_specifications']['value']['dual_time'])
        self.assertTrue(module['tide_moon']['value']['tide_graph'])

    def test_official_uk_price_dated_availability_and_indicative_fx_are_separate_from_unknown_us_release(self):
        for row in self.data['variants']:
            self.assertEqual(row['price']['currency'], 'GBP')
            self.assertEqual(row['price']['amount'], 45)
            self.assertEqual(row['price']['market'], 'UK')
            conversion = row['indicative_usd_conversion']
            self.assertEqual(conversion['rate'], 1.2804)
            self.assertEqual(conversion['converted_amount'], 57.62)
            self.assertEqual(conversion['date'], '2026-12-25')
            self.assertRegex(conversion['scope'], r'(?i)not a US MSRP')
            original = next(observation for observation in row['release_observations'] if observation['observed_on'] == '2026-12-25')
            self.assertEqual(original['listed_launch_window'], '2026-12')
            self.assertEqual(original['availability'], 'coming_soon')
            self.assertEqual(original['evidence_status'], 'supplied_dated_observation')
            self.assertRegex(original['scope'], r'(?i)not a confirmed first.sales day')
            current = row['current_availability_observation']
            self.assertEqual(current['observed_on'], self.data['updated'])
            self.assertEqual(current['availability'], 'out_of_stock')
            self.assertEqual(current['evidence_status'], 'individually_checked_primary')
            self.assertIsNone(row['details']['us_release_date'])
            self.assertIsNone(row['details']['us_msrp'])
            self.assertEqual(row['details']['band_fit_mm']['minimum'], 145)
            self.assertEqual(row['details']['band_fit_mm']['maximum'], 215)
            self.assertRegex(row['details']['band_fit_mm']['scope'], r'not lug width')
            self.assertIsNone(row['details']['display_technology'])
            self.assertIsNone(row['details']['bezel']['rotation_direction'])
            self.assertIsNone(row['details']['bezel']['click_count'])
        self.assertNotRegex(json.dumps(self.data['sources']), r'(?i)shockbase')

    def test_only_exact_documented_aliases_are_added_and_context_materials_keep_their_scope(self):
        for alias, canonical in self.data['aliases'].items():
            row = next(row for row in [*self.data['variants'], *self.data['context_examples']] if row['model'] == canonical)
            self.assertIn(alias, row['aliases'])
            evidence = row['alias_evidence'][alias]
            self.assertTrue(evidence['source_ids'])
            self.assertNotIn(alias, self.data['physical_model_ids'])
            wrapper = next(row for row in self.records if row['id'] == alias)
            self.assertEqual(set(wrapper['specs']), {importer.FIELD})
            self.assertNotIn(('model', alias, 'dimensions_mm'), self.updates)
        self.assertNotIn('WS-1900H-2AVDF', self.data['aliases'])
        by_model = {row['model']: row for row in self.data['context_examples']}
        for identifier in ('AE-1200WH-1AV', 'AE-1200WHD-1AV'):
            self.assertRegex(by_model[identifier]['checked_fields']['case_material'], r'(?i)resin')
        self.assertRegex(by_model['AE-1200WHD-1AV']['checked_fields']['band_material'], r'(?i)stainless steel')
        self.assertEqual(by_model['W-89HB-5AV']['checked_fields']['water_resistance_m'], 50)
        self.assertNotIn('case_material', by_model['W-89HL-2AV']['checked_fields'])
        self.assertNotIn(('model', 'W-89HL-2AV', 'case_material'), self.updates)

    def test_every_prior_catalog_and_index_identifier_and_category_survives(self):
        # These digests cover the complete pre-WS inventory, independently of
        # the three-watch master. Only declared new references are removed.
        old_catalog_refs = {'AE-1200WH-1AV'}
        new_catalog_refs = set(self.data['watch_identifiers']) - old_catalog_refs
        prior_catalog_ids = sorted(set(self.catalog['models']) - new_catalog_refs)
        self.assertEqual(len(prior_catalog_ids), 2823)
        self.assertEqual(specs.digest(prior_catalog_ids), '3fdda5bed50348cb5a6afe046336612ee9ca5c8585ef5710ca10d41a8382f01c')
        old_index_refs = old_catalog_refs | {'AE-1200WH-1A', 'AE-1200WHD-1A'}
        new_index_refs = set(self.data['watch_identifiers']) - old_index_refs
        index = specs.load(ROOT / 'data/search-index.json')
        # The newly supplied master also contributes its bare family reference.
        # It remains searchable context, separately from individual watch IDs.
        family_rows = [row for row in index['records'] if row['id'] == 'WS-1900H']
        self.assertEqual(len(family_rows), 1)
        self.assertEqual(family_rows[0]['category'], 'family')
        self.assertNotIn('WS-1900H', self.data['watch_identifiers'])
        self.assertNotIn('WS-1900H', self.catalog['models'])
        new_index_refs.add('WS-1900H')
        prior_categories = {row['id']: row['category'] for row in index['records'] if row['id'] not in new_index_refs}
        self.assertEqual(len(prior_categories), 34836)
        self.assertEqual(specs.digest(sorted(prior_categories)), 'b30589ef2978ca486fc06cf2440c2954700a3306b59019ef252b26ca137b1969')
        self.assertEqual(specs.digest(prior_categories), 'f366e204b60c3c92141e75a50451cb6bf70b9944f2b862b4ef4141bc893dff2f')
        self.assertEqual(specs.load(ROOT / 'data/reconciliation-report.json')['missing_model_count'], 0)

    def test_original_234_models_and_135_dated_snapshots_survive_exactly_with_only_three_current_additions(self):
        master = specs.load(ROOT / importer.MASTER)
        self.assertEqual(len(master['models']), 237)
        self.assertEqual(specs.digest(master['models'][:234]), BASELINE_MODELS_SHA256)
        self.assertEqual(specs.digest(master['dated_field_changes'][:135]), BASELINE_EVENTS_SHA256)
        self.assertEqual({row['model'] for row in master['models'][234:]}, MODELS)
        self.assertEqual(len(master['dated_field_changes']), 138)
        events = master['dated_field_changes'][135:]
        self.assertEqual({event['field'] for event in events}, {'ws1900_exact_model_addition'})
        self.assertEqual({event['model'] for event in events}, MODELS)
        self.assertTrue(all(event['previous_value'] is None for event in events))
        self.assertFalse(CONTEXT & {row['model'] for row in master['models']})
        self.assertFalse(set(self.data['aliases']) & {row['model'] for row in master['models']})
        history = [event for event in master['update_history'] if event.get('type') == importer.EVENT]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]['preserved_model_records_sha256'], BASELINE_MODELS_SHA256)
        self.assertEqual(history[0]['preserved_dated_field_changes_sha256'], BASELINE_EVENTS_SHA256)
        self.assertEqual(history[0]['historical_context_models_added'], 0)
        # Recreate the exact pre-WS master so the writer is tested independently
        # of the already generated repository artifacts.
        before = copy.deepcopy(master)
        before['models'] = before['models'][:234]
        before['dated_field_changes'] = before['dated_field_changes'][:135]
        before['update_history'] = [event for event in before['update_history'] if event.get('type') != importer.EVENT]
        before['supplemental_sources'] = [source for source in before['supplemental_sources'] if source.get('reference') != importer.REFERENCE]
        before['received'] = '2026-12-10'
        before['status'] = 'Cumulative2026 database; 234 canonical records after exact-key and documented regional-reference reconciliation. Historical source snapshots and partial verification limits remain explicit.'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, value in ((importer.REFERENCE, self.notes), (importer.MASTER, before)):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            once = importer.update_master(root)
            written = (root / importer.MASTER).read_bytes()
            self.assertEqual(once, master)
            self.assertEqual(importer.update_master(root), once)
            self.assertEqual((root / importer.MASTER).read_bytes(), written)

    def test_published_digital_and_band_codes_use_the_exact_archived_casio_guide(self):
        guide = self.data['sources']['casio_model_guide_archive']
        self.assertEqual(urlsplit(guide['original_url']).hostname, 'casiosupport.zendesk.com')
        self.assertIn('/360000656711-Timepiece-Model-Number-Explanation', guide['original_url'])
        self.assertEqual(guide['http_status'], 200)
        self.assertRegex(guide['snapshot_sha256'], r'^[a-f0-9]{64}$')
        citation = {**guide, 'permission': 'official_public_reference', 'accessed': guide['checked_on']}
        specs.validate_archive_source(citation)
        other_tenant = copy.deepcopy(citation)
        for field in ('url', 'original_url'):
            other_tenant[field] = other_tenant[field].replace('casiosupport.zendesk.com', 'unrelated.zendesk.com')
        with self.assertRaises(ValueError):
            specs.validate_archive_source(other_tenant)
        for code in ('H', 'WS', 'W', 'S', 'A'):
            self.assertRegex(self.data['prefix_policies'][code]['evidence'], r'owner_approved')
        self.assertIn('official_dial_code', self.data['prefix_policies']['V']['evidence'])
        self.assertRegex(guide['scope'], r'does not define H, WS, A or export')

    def test_guarded_import_keeps_reviewed_facts_rich_details_module_candidates_aliases_and_history(self):
        base = 'WS-1900H-1AV'
        row = next(row for row in self.data['variants'] if row['model'] == base)
        verified = {'value': 777, 'status': 'verified', 'sources': []}
        detail = {'value': 'Earlier exact-model detailed construction', 'status': 'pending_review', 'sources': []}
        rich = {'value': {'scope': 'Earlier exact usage', 'detail': 'Additional observations'}, 'status': 'pending_review', 'sources': []}
        candidates = {'value': ['9991', '9992'], 'status': 'pending_review', 'sources': []}
        aliases = {'value': ['WS-1900H-1AVER'], 'status': 'pending_review', 'sources': []}
        module = {'value': {'years_approx': 99, 'condition': 'Earlier checked usage'}, 'status': 'verified', 'sources': []}
        old = {'date': '2026-12-01', 'kind': 'model', 'id': base, 'field': 'case_material', 'reason': 'Prior exact review'}
        source = {'models': {base: {'id': base, 'specs': {'weight_g': copy.deepcopy(verified), 'case_material': copy.deepcopy(detail), 'supplied_model_details': copy.deepcopy(rich), 'module_candidates': copy.deepcopy(candidates), 'supplied_aliases': copy.deepcopy(aliases)}}, 'UNRELATED-1': {'id': 'UNRELATED-1', 'specs': {'weight_g': copy.deepcopy(verified)}}},
                  'modules': {'3598': {'id': '3598', 'specs': {'battery_runtime': copy.deepcopy(module)}}},
                  'report': {'ws1900_update': {'superseded_or_retained': [copy.deepcopy(old)]}}}
        once = importer.apply_to_catalog(source, ROOT)
        self.assertIs(once, source)
        current = once['models'][base]['specs']
        for field, value in [('weight_g', verified), ('case_material', detail), ('supplied_model_details', rich), ('module_candidates', candidates)]:
            self.assertEqual(current[field], value, field)
        self.assertNotIn('module_id', current)
        self.assertEqual(current['supplied_aliases']['value'], aliases['value'] + row['aliases'])
        self.assertEqual(once['modules']['3598']['specs']['battery_runtime'], module)
        self.assertEqual(once['models']['UNRELATED-1']['specs']['weight_g'], verified)
        history = once['report']['ws1900_update']['superseded_or_retained']
        self.assertEqual(history[0], old)
        for field, flag in [('weight_g', 'retained_verified'), ('case_material', 'retained_prior_detail'), ('supplied_model_details', 'retained_prior_detail'), ('module_id', 'retained_ambiguous')]:
            self.assertTrue(any(event['id'] == base and event['field'] == field and event.get(flag) for event in history), field)
        self.assertEqual(importer.apply_to_catalog(copy.deepcopy(once), ROOT), once)
        legacy = {'models': {base: {'id': base, 'module': '9999', 'specs': {}}}, 'modules': {}, 'report': {}}
        importer.apply_to_catalog(legacy, ROOT)
        self.assertEqual(legacy['models'][base]['module'], '9999')
        self.assertNotIn('module_id', legacy['models'][base]['specs'])


if __name__ == '__main__':
    unittest.main()
