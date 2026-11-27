"""Builder tests cover geometry, source contracts and output protection."""
from __future__ import annotations

import csv
from fractions import Fraction as F
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT/'h7_capacity/phase_regimes.py'
spec = importlib.util.spec_from_file_location('phase_regimes_under_test', FILE)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)
SOURCE = ROOT/'reported_results/H7/equal_country_policy_summaries.csv'
Q50 = ROOT/'h7_capacity/fixtures/H7_capacity_policy_menu_q50_R6.csv'


def points(*rows):
    return [m.Point(name, F(x), F(y)) for name, x, y in rows]


class GeometryTests(unittest.TestCase):
    def test_numeric_whitespace_rejected_explicitly(self):
        for text in (' .5', '.5 ', '\t.5', '.5\n', ' '):
            with self.assertRaisesRegex(ValueError, 'Whitespace around numeric value'):
                m.number(text, 'query_share')

    def test_intermediate_policies_and_exact_boundaries(self):
        result = m.analyse_menu(points(('B', 0, 0), ('Middle', '1/2', 2), ('Full', 1, 3)))
        self.assertEqual(result['Full']['regime']['upper_exact'], '2')
        self.assertEqual(result['Middle']['regime']['lower_exact'], '2')
        self.assertEqual(result['Middle']['regime']['upper_exact'], '4')
        self.assertEqual(result['Middle']['boundary_witnesses'], {'lower': ['Full'], 'upper': ['B']})
        self.assertIsNone(result['B']['regime']['upper_exact'])

    def test_unsupported_is_not_pairwise_dominated(self):
        r = m.analyse_menu(points(('B', 0, 0), ('Middle', '1/2', 1), ('Full', 1, 3)))['Middle']
        self.assertEqual(r['regime']['status'], 'empty')
        self.assertEqual(r['pairwise_dominators'], [])
        self.assertNotIn('lower_exact', r['regime'])

    def test_positive_singleton_and_all_tied_rivals(self):
        r = m.analyse_menu(points(('B', 0, 0), ('Middle', '1/2', 1), ('Full', 1, 2)))['Middle']
        self.assertEqual(r['regime']['lower_exact'], '2')
        self.assertEqual(r['regime']['upper_exact'], '2')
        self.assertTrue(r['regime']['singleton'])
        self.assertTrue(r['regime']['positive_exists'])
        self.assertEqual(r['boundary_witnesses']['lower'], ['B', 'Full'])

    def test_zero_only_winner_is_retained(self):
        r = m.analyse_menu(points(('B', 0, 0), ('Full', 1, 0)))['Full']
        self.assertTrue(r['regime']['nonnegative_exists'])
        self.assertFalse(r['regime']['positive_exists'])
        self.assertTrue(r['regime']['zero_winner'])
        self.assertTrue(r['regime']['singleton'])
        self.assertEqual(r['pairwise_dominators'], ['B'])

    def test_equal_slopes_and_duplicate_coordinates(self):
        r = m.analyse_menu(points(('A', '1/2', 2), ('Twin', '1/2', 2), ('Lower', '1/2', 1)))
        self.assertEqual(r['A']['duplicate_coordinate_policies'], ['Twin'])
        self.assertEqual(r['Lower']['same_share_superior_policies'], ['A', 'Twin'])
        self.assertEqual(r['Lower']['regime']['status'], 'empty')
        self.assertEqual(r['A']['boundary_witnesses']['lower'], ['Twin'])

    def test_tiny_positive_interval_not_discarded(self):
        r = m.analyse_menu(points(('B', 0, 0), ('Full', 1, '0.0000000000001')))['Full']
        self.assertTrue(r['regime']['positive_exists'])
        self.assertEqual(r['regime']['upper_exact'], '1/10000000000000')

    def test_nearly_equal_shares_are_distinct(self):
        r = m.analyse_menu(points(('B', 0, 0), ('A', '.5', 1), ('Higher', '.5000000000001', '1.000000000001')))
        self.assertEqual(r['A']['same_share_superior_policies'], [])
        self.assertEqual(r['A']['regime']['status'], 'empty')

    def test_selected_can_win_and_is_not_hardcoded(self):
        r = m.analyse_menu(points(('B', 0, 0), ('Selected', '.5', 2), ('Full', 1, 3)))
        self.assertTrue(r['Selected']['regime']['positive_exists'])

    def test_common_offset_preserves_geometry_only_when_applied_to_baseline_too(self):
        menu = points(('B', 0, 0), ('Middle', '.5', 2), ('Selected', '.75', '2.5'), ('Full', 1, 3))
        offset = F(7, 10)
        shifted = [m.Point(p.policy, p.query_share, p.anchored_pp - offset) for p in menu]
        self.assertEqual(m.analyse_menu(menu), m.analyse_menu(shifted))
        reset_baseline = [m.Point(p.policy, p.query_share, F(0) if p.policy == 'B' else p.anchored_pp)
                          for p in shifted]
        self.assertNotEqual(m.analyse_menu(menu), m.analyse_menu(reset_baseline))
        self.assertEqual(m.analyse_menu(reset_baseline)['Middle']['regime']['upper_exact'], '13/5')

    def test_geometry_input_validation(self):
        for values in ([], points(('A', 0, 0), ('A', 1, 1)), points(('A', '1.1', 1))):
            with self.assertRaises(ValueError):
                m.analyse_menu(values)
        with self.assertRaises(ValueError):
            m.analyse_menu([m.Point('A', .5, F(1))])


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        with SOURCE.open() as handle:
            reader = csv.DictReader(handle)
            self.headers = reader.fieldnames
            self.rows = list(reader)

    def tearDown(self):
        self.temp.cleanup()

    def fixture(self, rows=None, headers=None):
        path = self.directory/'input.csv'
        with path.open('w', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=headers or self.headers, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(self.rows if rows is None else rows)
        return path

    def rejected(self, rows=None, headers=None):
        with self.assertRaises(ValueError):
            m.build_result(self.fixture(rows, headers), 'h7-aggregate', 'acquisition6')

    def test_real_complete_grids_and_both_explicit_menus(self):
        for menu, count in (('acquisition6', 96), ('extended7', 112)):
            result = m.build_result(SOURCE, 'h7-aggregate', menu)
            self.assertEqual(len(result['groups']), 16)
            self.assertEqual(sum(len(g['policies']) for g in result['groups']), count)
        q50 = m.build_result(Q50, 'h7-q50', 'acquisition6')
        self.assertEqual(len(q50['groups']), 4)
        self.assertEqual(sum(len(g['policies']) for g in q50['groups']), 24)
        with self.assertRaises(ValueError):
            m.build_result(Q50, 'h7-q50', 'extended7')

    def test_missing_model_column_and_duplicate_keys_fail(self):
        self.rejected(headers=[h for h in self.headers if h != 'family'])
        self.rejected(self.rows + [self.rows[0]])

    def test_missing_full_or_grid_row_fails(self):
        self.rejected([r for r in self.rows if r['policy'] != 'Full'])
        self.rejected(self.rows[:-1])
        self.rejected([])

    def test_invalid_country_unknown_learner_policy_and_quota_fail(self):
        for field, value in (('country_n', '10'), ('family', 'Logistic'), ('policy', 'Other'), ('quota', '.6')):
            rows = [dict(r) for r in self.rows]
            rows[0][field] = value
            self.rejected(rows)

    def test_nonfinite_and_bad_shares_fail(self):
        for value in ('NaN', 'Infinity', '-.01', '1.01', '', '1/2'):
            rows = [dict(r) for r in self.rows]
            rows[0]['query_weight_fraction_mean'] = value
            self.rejected(rows)

    def test_baseline_and_full_endpoint_contracts(self):
        for policy, column, value in (('B', 'query_weight_fraction_mean', '.1'),
                                      ('Full', 'query_firm_fraction_mean', '.9')):
            rows = [dict(r) for r in self.rows]
            next(r for r in rows if r['policy'] == policy)[column] = value
            self.rejected(rows)

    def test_identity_failure_and_source_precision_preserved(self):
        rows = [dict(r) for r in self.rows]
        rows[0]['raw_B_capacity_difference_pp_mean'] = '20'
        self.rejected(rows)
        result = m.build_result(SOURCE, 'h7-aggregate', 'acquisition6')
        group = next(g for g in result['groups'] if g['learner'] == 'logistic'
                     and g['quota_fraction'] == '1/2' and g['share_basis'] == 'weighted_mass')
        band = next(p for p in group['policies'] if p['policy'] == 'Band_0.5')
        self.assertEqual(F(band['raw_pp']['exact']), F('3.4741651281883366'))
        self.assertEqual(F(band['anchored_pp']['exact']), F('3.5928108901644893'))

    def test_small_pp_units_are_never_inferred_by_magnitude(self):
        # Scale all capacity/inverse differences consistently; input units stay
        # percentage points even when every effect is below 0.5 pp.
        rows = [dict(r) for r in self.rows]
        for r in rows:
            q = F(r['quota'])
            b = F(r['B_inverse_at_B_cases_mean'])
            e = F(r['B_inverse_at_policy_cases_mean'])
            r['B_inverse_at_B_cases_mean'] = m.decimal_text(q + (b-q)/100)
            r['B_inverse_at_policy_cases_mean'] = m.decimal_text(q + (e-q)/100)
            for key in ('raw_B_capacity_difference_pp_mean', 'anchored_B_capacity_difference_pp_mean'):
                r[key] = m.decimal_text(F(r[key])/100)
        result = m.build_result(self.fixture(rows), 'h7-aggregate', 'acquisition6')
        r = next(p for g in result['groups'] if g['learner'] == 'logistic'
                 and g['quota_fraction'] == '1/2' and g['share_basis'] == 'weighted_mass'
                 for p in g['policies'] if p['policy'] == 'Full')
        self.assertEqual(F(r['anchored_pp']['exact']), F('4.346383040747388')/100)

    def test_cost_and_count_sensitivity_are_separate(self):
        result = m.build_result(SOURCE, 'h7-aggregate', 'acquisition6')
        for group in result['groups']:
            for p in group['policies']:
                if group['share_basis'] == 'establishment_count':
                    self.assertIsNone(p['raw_weighted_conditional_cost_ratio_percent'])
                else:
                    self.assertIsNone(p['raw_count_sensitivity_ratio'])
                if F(p['query_share']['exact']) == 0:
                    self.assertIsNone(p['anchored_slope_percent'])

    def test_output_protection_hashes_and_empty_regimes(self):
        result = m.build_result(SOURCE, 'h7-aggregate', 'acquisition6')
        protected = self.directory/'protected'
        protected.mkdir()
        with self.assertRaises(ValueError):
            m.write_outputs(result, protected/'new', (protected,))
        out = self.directory/'output'
        receipt = m.write_outputs(result, out)
        self.assertEqual(receipt['status'], 'BUILT')
        self.assertEqual(receipt['policy_record_count'], 96)
        self.assertEqual(json.loads((out/'phase_regimes.json').read_text()), result)
        with self.assertRaises(ValueError):
            m.write_outputs(result, out)
        for group in result['groups']:
            for policy in group['policies']:
                if policy['regime']['status'] == 'empty':
                    self.assertNotIn('upper_exact', policy['regime'])
                    self.assertFalse(policy['regime']['upper_included'])


if __name__ == '__main__':
    unittest.main()
