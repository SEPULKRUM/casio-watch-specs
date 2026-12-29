import copy
import hashlib
import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import catalog
import mnt_import as importer
import specs

ROOT = Path(__file__).resolve().parents[1]
MASTER_SHA256 = '6de75406f798c189a778ccb6d0ef396ebd21ad70bae12facd1e4b9c0d5948fac'
CONFIGURATIONS = {
    'DW-5600MNT-1': ('DW-5600MNT-1JR', ['DW', '5600', 'MNT', '1', 'JR']),
    'DW-5600MNT-8': ('DW-5600MNT-8JR', ['DW', '5600', 'MNT', '8', 'JR']),
    'AW-500MNT-1A': ('AW-500MNT-1AJR', ['AW', '500', 'MNT', '1A', 'JR']),
    'AW-500MNT-8A': ('AW-500MNT-8AJR', ['AW', '500', 'MNT', '8A', 'JR']),
}
EXTERIOR_FIELDS = {
    'dimensions_mm', 'weight_g', 'case_material', 'band_material', 'glass',
    'water_resistance_rating', 'water_resistance_m', 'water_resistance_bar',
    'color', 'case_finish', 'display_polarity', 'neobrite',
}


class MntImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = specs.load(ROOT / importer.REFERENCE)
        cls.records, cls.data = importer.payload(ROOT)

    def test_reproducible_artifacts_bound_to_supplied_evidence_and_eight_exact_identifiers(self):
        for name, content in importer.artifacts(ROOT).items():
            self.assertEqual((ROOT / name).read_text(), content, name)
        catalog.validate_user_evidence(ROOT, self.records)
        self.assertEqual(self.data['source_sha256'], specs.digest(self.notes))
        self.assertEqual(self.data['source_file_sha256'], hashlib.sha256((ROOT / importer.REFERENCE).read_bytes()).hexdigest())
        self.assertTrue(all(set(record['specs']) == {importer.FIELD} for record in self.records))
        self.assertEqual({row['model'] for row in self.data['variants']}, set(CONFIGURATIONS))
        self.assertEqual(len(self.data['physical_model_ids']), 4)
        expected = set(CONFIGURATIONS) | {japan for japan, _ in CONFIGURATIONS.values()}
        self.assertEqual(set(self.data['watch_identifiers']), expected)
        self.assertEqual(len(self.data['watch_identifiers']), 8)
        self.assertEqual(self.data['category_resolutions'], dict.fromkeys(expected, 'watch'))
        self.assertEqual(self.data['reconciliation']['new_physical_models'], 0)
        self.assertEqual(self.data['reconciliation']['new_historical_physical_models'], 0)
        self.assertEqual(self.data['reconciliation']['existing_indexed_watch_variants'], 4)
        self.assertEqual(self.data['reconciliation']['new_catalog_models'], 4)
        self.assertEqual(self.data['reconciliation']['new_historical_catalog_records'], 4)
        for record in self.records:
            specs.validate(record)
        for row in self.data['variants']:
            japan, tokens = CONFIGURATIONS[row['model']]
            self.assertEqual(row['japan_reference'], japan)
            self.assertEqual(row['aliases'], [japan])
            self.assertEqual([part['component'] for part in row['model_code_breakdown']], tokens)
            self.assertEqual(''.join(tokens), japan.replace('-', ''))
            self.assertEqual(row['japan_market_release_month'], '2021-06')
            self.assertRegex(row['release_classification'], r'historical|2021')

    def test_exact_watch_measurements_and_neobrite_do_not_become_shared_module_exteriors(self):
        updates = {(row['kind'], row['id'], row['field']): row['fact']['value'] for row in self.data['updates']}
        self.assertEqual(set(self.data['module_profiles']), {'3229', '3421', '3489', '5416'})
        for row in self.data['variants']:
            fields = row['checked_fields']
            aw = row['model'].startswith('AW-')
            self.assertEqual(row['display'], 'analog-digital' if aw else 'digital')
            self.assertEqual(fields['dimensions_mm'], dict(zip(('length', 'width', 'thickness'), (55.2, 47.7, 14.7) if aw else (48.9, 42.8, 13.4))))
            self.assertEqual(fields['weight_g'], 58 if aw else 53)
            self.assertEqual(updates[('model', row['model'], 'weight_g')], fields['weight_g'])
            self.assertEqual(updates[('model', row['model'], 'dimensions_mm')], fields['dimensions_mm'])
            watch = updates[('model', row['model'], 'supplied_model_details')]
            self.assertEqual(watch['display'], 'analog-digital' if aw else 'digital')
            self.assertEqual(watch['construction'], 'Shock resistant')
            self.assertEqual(watch['first_japan_release_month'], '2021-06')
            self.assertEqual(watch['msrp_jpy_tax_included'], 15950 if aw else 13750)
            self.assertRegex(watch['price_scope'], r'(?i)historical|original')
            if aw:
                self.assertIs(fields['neobrite']['present'], True)
                self.assertRegex(fields['neobrite']['scope'], r'(?i)watch exterior|dial')
                self.assertTrue(row['field_evidence']['neobrite']['source_ids'])
                self.assertEqual(watch['neobrite'], fields['neobrite'])
            else:
                self.assertNotIn('neobrite', watch)
            for field in ('stopwatch', 'timer', 'battery_cell', 'battery_runtime', 'calendar'):
                self.assertNotIn(('model', row['model'], field), updates)
        for module, profile in self.data['module_profiles'].items():
            self.assertFalse(EXTERIOR_FIELDS & profile['checked_fields'].keys(), module)
            module_updates = {field: value for (kind, identifier, field), value in updates.items() if kind == 'module' and identifier == module}
            self.assertFalse(EXTERIOR_FIELDS & module_updates.keys(), module)
            self.assertEqual(module_updates['battery_cell'], 'CR1616' if module == '3489' else 'CR2016')
            self.assertEqual(module_updates['battery_runtime']['years_approx'], 7 if module == '5416' else 2)
            self.assertEqual(module_updates['stopwatch']['resolution_seconds_first_hour'], .01)
            self.assertEqual(module_updates['stopwatch']['resolution_seconds_after_first_hour'], 1)
            self.assertEqual(module_updates['stopwatch']['capacity_hours'], 24)
            self.assertEqual(module_updates['accuracy_seconds_per_month'], 15)
            if module == '5416':
                self.assertTrue(module_updates['supplied_module_specifications']['dual_time']['supported'])
                self.assertEqual(module_updates['supplied_module_specifications']['alarm']['type'], 'Daily alarm')
                self.assertNotIn('timer', module_updates)
            else:
                self.assertEqual(module_updates['timer']['range_hours'], 24)
                self.assertTrue(module_updates['timer']['auto_repeat'])
        self.assertFalse(any(update['field'] == 'release_date' for update in self.data['updates']))

    def test_single_modules_are_supported_by_exact_archived_metadata_not_combined_guide_inference(self):
        updates = {(row['kind'], row['id'], row['field']): row['fact'] for row in self.data['updates']}
        for row in self.data['variants']:
            base = row['model']
            module = '3229' if base.startswith('DW-') else '5416'
            association = row['module_association']
            self.assertEqual(association['status'], 'individually_confirmed')
            self.assertEqual(association['module_number'], module)
            self.assertEqual(association['proof_kind'], 'exact_archived_product_metadata')
            self.assertTrue(association['proof_source_ids'])
            self.assertEqual(updates[('model', base, 'module_id')]['value'], module)
            for source_id in association['proof_source_ids']:
                source = self.data['sources'][source_id]
                self.assertEqual(source['kind'], 'product')
                self.assertEqual(source['observed_module_number'], module)
                self.assertIn(source['observed_model_reference'], {base, row['japan_reference']})
                self.assertEqual(urlsplit(source['original_url']).hostname, 'www.casio.com')
                self.assertIn('/product.' + base + '/', source['original_url'])
                self.assertRegex(source['archive_timestamp'], r'^\d{14}$')
                self.assertRegex(source['snapshot_sha256'], r'^[a-f0-9]{64}$')
                self.assertTrue(source['url'].startswith('https://web.archive.org/web/' + source['archive_timestamp'] + '/'))
                self.assertTrue(any(citation.get('snapshot_sha256') == source['snapshot_sha256'] and citation.get('original_url') == source['original_url'] for citation in updates[('model', base, 'module_id')]['sources']))
            self.assertIn('/' + module + '/qw' + module + '_EN.pdf', association['manual_url'])
            if base.startswith('DW-'):
                self.assertIsNone(row['uploaded_module_number'])
                self.assertRegex(row['uploaded_module_note'], r'combined|multi-number')
                self.assertEqual(association['combined_guide_modules'], ['3229', '3421', '3489'])
                self.assertRegex(association['guide_scope'], r'(?i)(?:alone.*(?:not|cannot)|(?:not|cannot).*alone)')

    def test_historical_import_keeps_the_pre_ws_2026_master_byte_for_byte(self):
        master = specs.load(ROOT / importer.MASTER)
        ws_models = {'WS-1900H-1AV', 'WS-1900H-2AV', 'WS-1900H-3AV'}
        self.assertEqual(len(master['models']), 237)
        self.assertEqual({row['model'] for row in master['models'][234:]}, ws_models)
        self.assertFalse(set(self.data['watch_identifiers']) & {row['model'] for row in master['models']})
        self.assertEqual(self.data['reconciliation']['new_2026_physical_models'], 0)
        # Only the three separately tested WS additions may be removed to
        # reconstruct the complete historical baseline, including its old facts.
        baseline = copy.deepcopy(master)
        baseline['models'] = baseline['models'][:234]
        baseline['dated_field_changes'] = [event for event in baseline['dated_field_changes'] if event.get('field') != 'ws1900_exact_model_addition']
        baseline['update_history'] = [event for event in baseline['update_history'] if event.get('type') != 'WS-1900H three-watch exact-source addition2026-12-25']
        baseline['supplemental_sources'] = [source for source in baseline['supplemental_sources'] if source.get('reference') != 'research/supplied-ws1900-2026-12-25.json']
        baseline['received'] = '2026-12-10'
        baseline['status'] = 'Cumulative2026 database; 234 canonical records after exact-key and documented regional-reference reconciliation. Historical source snapshots and partial verification limits remain explicit.'
        original_bytes = (json.dumps(baseline, ensure_ascii=False, indent=2) + '\n').encode()
        self.assertEqual(hashlib.sha256(original_bytes).hexdigest(), MASTER_SHA256)

    def test_guarded_overlay_retains_reviewed_facts_rich_detail_alias_union_and_module_ambiguity(self):
        base = 'AW-500MNT-1A'
        row = next(row for row in self.data['variants'] if row['model'] == base)
        reviewed = {'value': 777, 'status': 'verified', 'sources': [{'url': 'https://www.casio.com/prior-exact-source'}]}
        detail = {'value': 'Earlier detailed resin case and bezel observation', 'status': 'pending_review', 'sources': []}
        watch_details = {'value': {'display': 'Earlier detailed analog-digital description', 'scope': 'Prior exact-watch source observation'}, 'status': 'pending_review', 'sources': []}
        candidates = {'value': ['9991', '9992'], 'status': 'pending_review', 'sources': []}
        aliases = {'value': ['AW-500MNT-1AER'], 'status': 'pending_review', 'sources': []}
        function = {'value': {'years_approx': 99, 'condition': 'Previously checked usage detail'}, 'status': 'verified', 'sources': []}
        function_detail = {'value': {'type': 'EL backlight', 'afterglow': True, 'usage_note': 'Earlier exact module usage detail'}, 'status': 'pending_review', 'sources': []}
        old_history = {'date': '2021-06-01', 'kind': 'model', 'id': base, 'field': 'case_material', 'retained_prior_detail': True, 'reason': 'Earlier exact-source review retained'}
        source = {'models': {
            base: {'id': base, 'specs': {'weight_g': copy.deepcopy(reviewed), 'case_material': copy.deepcopy(detail), 'supplied_model_details': copy.deepcopy(watch_details), 'module_candidates': copy.deepcopy(candidates), 'supplied_aliases': copy.deepcopy(aliases)}},
            'UNRELATED-1': {'id': 'UNRELATED-1', 'specs': {'weight_g': copy.deepcopy(reviewed)}},
        }, 'modules': {'5416': {'id': '5416', 'specs': {'battery_runtime': copy.deepcopy(function), 'illumination': copy.deepcopy(function_detail)}}}, 'report': {'mnt_update': {'superseded_or_retained': [copy.deepcopy(old_history)]}}}
        once = importer.apply_to_catalog(source, ROOT)
        self.assertIs(once, source)
        current = once['models'][base]['specs']
        self.assertEqual(current['weight_g'], reviewed)
        self.assertEqual(current['case_material'], detail)
        self.assertEqual(current['supplied_model_details'], watch_details)
        self.assertEqual(current['module_candidates'], candidates)
        self.assertNotIn('module_id', current)
        self.assertEqual(current['supplied_aliases']['value'], aliases['value'] + row['aliases'])
        self.assertEqual(once['models']['UNRELATED-1']['specs']['weight_g'], reviewed)
        self.assertEqual(once['modules']['5416']['specs']['battery_runtime'], function)
        self.assertEqual(once['modules']['5416']['specs']['illumination'], function_detail)
        history = once['report']['mnt_update']['superseded_or_retained']
        self.assertEqual(history[0], old_history)
        for flag, field in [('retained_verified', 'weight_g'), ('retained_ambiguous', 'module_id'), ('retained_prior_detail', 'case_material'), ('retained_prior_detail', 'supplied_model_details')]:
            self.assertTrue(any(event.get(flag) and event['id'] == base and event['field'] == field for event in history), flag)
        self.assertTrue(any(event['field'] == 'supplied_aliases' and event['superseded_fact'] == aliases for event in history))
        self.assertTrue(any(event['id'] == '5416' and event['field'] == 'illumination' and event.get('retained_prior_detail') for event in history))
        before = copy.deepcopy(once)
        self.assertEqual(importer.apply_to_catalog(once, ROOT), before)
        for identifier in CONFIGURATIONS:
            legacy = {'models': {identifier: {'id': identifier, 'module': '9999', 'specs': {}}}, 'modules': {}, 'report': {}}
            result = importer.apply_to_catalog(legacy, ROOT)
            self.assertEqual(result['models'][identifier]['module'], '9999')
            self.assertNotIn('module_id', result['models'][identifier]['specs'])
            self.assertTrue(any(event.get('retained_ambiguous') and event['id'] == identifier for event in result['report']['mnt_update']['superseded_or_retained']))


if __name__ == '__main__':
    unittest.main()
