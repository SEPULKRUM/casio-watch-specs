import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import catalog
import module3525_import as importer
import specs

ROOT = Path(__file__).resolve().parents[1]
CURRENT = {'DW-5600MTM-8', 'DWE-5600MTM-8', 'DW-5600MNC-1JF'}
BASES = {
    'DW-5600UE-1', 'DW-5600MTM-8', 'DWE-5600MTM-8', 'DW-5600UBB-1',
    'DW-5600BCE-1', 'DW-5600RW-1', 'DW-5600RGM-1', 'DW-5600MNC-1',
    'DW-5610UU-8', 'DW-5750UE-1', 'GM-5600U-1', 'GM-5600UB-1', 'DWE-5657RE-1',
}


class Module3525ImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = specs.load(ROOT / importer.REFERENCE)
        cls.records, cls.data = importer.payload(ROOT)

    def test_reproducible_artifacts_and_exact_supplied_evidence(self):
        for name, content in importer.artifacts(ROOT).items():
            self.assertEqual((ROOT / name).read_text(), content, name)
        catalog.validate_user_evidence(ROOT, self.records)
        self.assertEqual(self.data['source_sha256'], specs.digest(self.notes))
        self.assertEqual(self.data['source_file_sha256'], hashlib.sha256((ROOT / importer.REFERENCE).read_bytes()).hexdigest())
        self.assertTrue(all(set(record['specs']) == {importer.FIELD} for record in self.records))
        self.assertEqual({row['model_base'] for row in self.data['variants']}, BASES)
        self.assertEqual(len(self.data['physical_model_ids']), 13)
        self.assertEqual(len(self.data['watch_identifiers']), 27)
        self.assertEqual(len(set(self.data['watch_identifiers'])), 27)
        for record in self.records:
            specs.validate(record)
        for row in self.data['variants']:
            self.assertEqual(''.join(part['component'] for part in row['model_code_breakdown']), row['japan_reference'].replace('-', ''))
            for field in ('official_product_url', 'official_support_url'):
                parsed = urlsplit(row[field])
                self.assertEqual(parsed.scheme, 'https')
                self.assertEqual(parsed.hostname, 'www.casio.com')
                self.assertIn(row['model_base'], parsed.path)
            self.assertEqual(row['module_association']['status'], 'individually_confirmed')
            source = self.data['sources'][row['module_association']['support_source_id']]
            self.assertEqual(source['url'], row['official_support_url'])
            self.assertEqual(source['http_status'], 200)
            self.assertTrue(source['module_3525_confirmed'])
            self.assertTrue(any('/3525' in url for url in source['guide_links']))
            self.assertIn('not proof', row['module_association']['scope'])
        self.assertEqual(len(self.data['independent_source_checks']), 27)
        self.assertEqual(self.data['aliases']['DW-5600BCE-1'], 'DW5600BCE-1')

    def test_module_history_namespace_never_becomes_a_search_identifier(self):
        index = specs.load(ROOT / 'data/search-index.json')
        self.assertFalse(any(row['id'].upper() == 'MODULE:3525' for row in index['records']))
        report = specs.load(ROOT / 'data/reconciliation-report.json')
        unresolved = report['unresolved_identifiers']
        self.assertNotIn('MODULE:3525', json.dumps(unresolved).upper())

    def test_module_manual_functions_do_not_include_watch_exteriors(self):
        updates = {(row['kind'], row['id'], row['field']): row['fact']['value'] for row in self.data['updates']}
        module = {field: value for (kind, identifier, field), value in updates.items() if kind == 'module'}
        self.assertFalse(importer.PHYSICAL_FIELDS & module.keys())
        self.assertEqual(module['battery_cell'], 'CR2016')
        self.assertEqual(module['battery_runtime']['years_approx'], 5)
        self.assertEqual(module['accuracy_seconds_per_month'], 15)
        stopwatch = module['stopwatch']
        self.assertEqual(stopwatch['resolution_seconds_first_hour'], .01)
        self.assertEqual(stopwatch['resolution_seconds_after_first_hour'], 1)
        self.assertEqual(stopwatch['measuring_capacity'], '23:59:59')
        self.assertEqual(stopwatch['capacity_hours'], 24)
        self.assertEqual(module['timer']['measurement_unit_seconds'], 1)
        self.assertEqual(module['timer']['range_hours'], 24)
        self.assertTrue(module['timer']['auto_repeat'])
        self.assertFalse(any(row['field'] == 'release_date' for row in self.data['updates']))
        for row in self.data['updates']:
            if row['kind'] == 'model':
                self.assertNotIn(row['field'], {'stopwatch', 'timer', 'battery_cell', 'battery_runtime', 'calendar'})
        remaster = next(row for row in self.data['variants'] if row['model_base'] == 'DWE-5657RE-1')
        self.assertIsNone(remaster['checked_fields']['carbon_core_guard'])
        self.assertIn('carbon_core_guard', remaster['pending_verification_fields'])
        self.assertIn('not state Carbon Core Guard', remaster['source_scope_correction'])
        dw = next(row for row in self.data['variants'] if row['model_base'] == 'DW-5600MTM-8')
        dwe = next(row for row in self.data['variants'] if row['model_base'] == 'DWE-5600MTM-8')
        self.assertEqual(dw['checked_fields']['dimensions_mm']['width'], 42.8)
        self.assertEqual(dwe['checked_fields']['dimensions_mm']['width'], 43.8)
        self.assertNotEqual(dw['checked_fields']['weight_g'], dwe['checked_fields']['weight_g'])
        self.assertTrue(dwe['checked_fields']['carbon_core_guard'])

    def test_overlay_preserves_verified_details_ambiguity_aliases_and_history(self):
        identifier = self.data['variants'][0]['model']
        verified = {'value': 777, 'status': 'verified', 'sources': [{'url': 'https://www.casio.com/prior-exact-source'}]}
        candidates = {'value': ['9991', '9992'], 'status': 'pending_review', 'sources': []}
        aliases = {'value': ['DW-5600UE-1ER'], 'status': 'pending_review', 'sources': []}
        detail = {'value': 'Earlier exact-model material detail', 'status': 'pending_review', 'sources': []}
        conflicting = {'value': '9999', 'status': 'verified', 'sources': []}
        source = {'models': {
            identifier: {'id': identifier, 'specs': {'weight_g': copy.deepcopy(verified), 'module_candidates': copy.deepcopy(candidates), 'supplied_aliases': copy.deepcopy(aliases), 'case_material': copy.deepcopy(detail)}},
            'DWE-5600MTM-8': {'id': 'DWE-5600MTM-8', 'specs': {'module_id': copy.deepcopy(conflicting)}},
            'UNRELATED-1': {'id': 'UNRELATED-1', 'specs': {'weight_g': copy.deepcopy(verified)}},
        }, 'modules': {}, 'report': {}}
        once = importer.apply_to_catalog(source, ROOT)
        current = once['models'][identifier]['specs']
        self.assertEqual(current['weight_g'], verified)
        self.assertEqual(current['module_candidates'], candidates)
        self.assertNotIn('module_id', current)
        self.assertEqual(current['case_material'], detail)
        self.assertEqual(current['supplied_aliases']['value'], aliases['value'] + self.data['variants'][0]['aliases'])
        self.assertEqual(once['models']['DWE-5600MTM-8']['specs']['module_id'], conflicting)
        self.assertEqual(once['models']['UNRELATED-1']['specs']['weight_g'], verified)
        history = once['report']['module3525_update']['superseded_or_retained']
        for flag, field in [('retained_verified', 'weight_g'), ('retained_ambiguous', 'module_id'), ('retained_prior_detail', 'case_material')]:
            self.assertTrue(any(event.get(flag) and event['id'] == identifier and event['field'] == field for event in history), flag)
        self.assertTrue(any(event['field'] == 'supplied_aliases' and event['superseded_fact'] == aliases for event in history))
        self.assertEqual(importer.apply_to_catalog(copy.deepcopy(once), ROOT), once)

    def test_current_master_changes_only_three_existing_watches_and_is_idempotent(self):
        master = specs.load(ROOT / importer.MASTER)
        # Reconstruct the pre-import master from its retained snapshots, then
        # exercise the real writer in a temporary directory.
        before = copy.deepcopy(master)
        # The December25 addition is later than this historical writer. Restore
        # its complete234-record baseline, including an exact original byte hash,
        # before exercising the December10 update again.
        self.assertEqual(len(before['models']), 237)
        self.assertEqual({row['model'] for row in before['models'][234:]}, {'WS-1900H-1AV', 'WS-1900H-2AV', 'WS-1900H-3AV'})
        before['models'] = before['models'][:234]
        before['dated_field_changes'] = [event for event in before['dated_field_changes'] if event.get('field') != 'ws1900_exact_model_addition']
        before['update_history'] = [event for event in before['update_history'] if event.get('type') != 'WS-1900H three-watch exact-source addition2026-12-25']
        before['supplemental_sources'] = [source for source in before['supplemental_sources'] if source.get('reference') != 'research/supplied-ws1900-2026-12-25.json']
        before['received'] = '2026-12-10'
        before['status'] = 'Cumulative2026 database; 234 canonical records after exact-key and documented regional-reference reconciliation. Historical source snapshots and partial verification limits remain explicit.'
        self.assertEqual(hashlib.sha256((json.dumps(before, ensure_ascii=False, indent=2) + '\n').encode()).hexdigest(), '6de75406f798c189a778ccb6d0ef396ebd21ad70bae12facd1e4b9c0d5948fac')
        new_fields = {'module_3525_exact_model_observation', 'module_3525_operating_guide_observation'}
        for event in master['dated_field_changes']:
            if event['field'] == 'module_3525_exact_model_observation':
                index = next(i for i, row in enumerate(before['models']) if row['model'] == event['model'])
                before['models'][index] = copy.deepcopy(event['previous_value'])
            elif event['field'] == 'module_3525_operating_guide_observation':
                before['module_updates'] = copy.deepcopy(event['previous_value'])
        before['dated_field_changes'] = [event for event in before['dated_field_changes'] if event['field'] not in new_fields]
        before['update_history'] = [event for event in before['update_history'] if not event.get('type', '').startswith('Module 3525 exact-model')]
        checksum = self.data['source_document_sha256']
        before['supplemental_sources'] = [source for source in before['supplemental_sources'] if source.get('sha256') != checksum]
        original_rows = {row['model']: row for row in before['models']}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, value in ((importer.REFERENCE, self.notes), (importer.MASTER, before)):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            once = importer.update_master(root)
            written = (root / importer.MASTER).read_bytes()
            self.assertEqual(importer.update_master(root), once)
            self.assertEqual((root / importer.MASTER).read_bytes(), written)
        current_rows = {row['model']: row for row in once['models']}
        self.assertEqual(len(current_rows), 234)
        self.assertEqual(set(current_rows), set(original_rows))
        self.assertEqual({identifier for identifier in original_rows if original_rows[identifier] != current_rows[identifier]}, CURRENT)
        self.assertEqual(once['dated_field_changes'][:len(before['dated_field_changes'])], before['dated_field_changes'])
        self.assertEqual(once['update_history'][:len(before['update_history'])], before['update_history'])
        events = [event for event in once['dated_field_changes'] if event['field'] == 'module_3525_exact_model_observation']
        self.assertEqual({event['model'] for event in events}, CURRENT)
        self.assertEqual(len(events), 3)
        for event in events:
            self.assertEqual(event['previous_value'], original_rows[event['model']])
            self.assertEqual(event['new_value'], current_rows[event['model']])
            self.assertEqual(event['source_document_sha256'], checksum)
            self.assertEqual(current_rows[event['model']]['module_number'], '3525')
            for field in ('release_year', 'release_month', 'japan_release_month', 'japan_release_day'):
                self.assertEqual(current_rows[event['model']].get(field), original_rows[event['model']].get(field))
        self.assertEqual(len(self.data['reconciliation']['historical_models']), 10)
        self.assertFalse(set(self.data['reconciliation']['historical_models']) & set(current_rows))


if __name__ == '__main__':
    unittest.main()
