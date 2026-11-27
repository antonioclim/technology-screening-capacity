"""Scale and feasibility regressions for the retrospective capacity inverse."""
import math
import unittest

import numpy as np

from acquisition_primitives import allocate, band_mask, capacity_equivalent, sector_fixed_allocate


class LocalToleranceTests(unittest.TestCase):
    def test_positive_target_inside_tiny_case_block(self):
        for scale in (1e-150, 1e-100, 1e-20, 1.0, 1e100):
            with self.subTest(scale=scale):
                result = capacity_equivalent([2, 1], [scale, scale], [1, 0], scale / 2)
                self.assertAlmostEqual(result, 0.25, places=14)

    def test_positive_target_with_no_cases_is_infeasible(self):
        for target in (1e-150, 1e-20, 1e-15, 1.0):
            with self.subTest(target=target), self.assertRaises(ValueError):
                capacity_equivalent([2, 1], [1, 1], [0, 0], target)

    def test_target_above_tiny_total_is_infeasible(self):
        for scale in (1e-150, 1e-100, 1e-20, 1.0):
            with self.subTest(scale=scale), self.assertRaises(ValueError):
                capacity_equivalent([2, 1], [scale, scale], [1, 0], 2 * scale)

    def test_future_large_case_mass_does_not_erase_early_interpolation(self):
        for later in (1e10, 1e20, 1e100):
            expected = 0.5 / math.fsum([1.0, 1.0, later])
            observed = capacity_equivalent([3, 2, 1], [1, 1, later], [1, 0, 1], 0.5)
            self.assertTrue(math.isclose(observed, expected, rel_tol=1e-14, abs_tol=0.0))

    def test_tiny_plateau_returns_its_left_endpoint(self):
        for scale in (1e-100, 1e-20, 1.0, 1e100):
            observed = capacity_equivalent([4, 3, 2, 1], np.ones(4) * scale,
                                           [1, 0, 0, 1], scale)
            self.assertEqual(observed, 0.25)

    def test_true_zero_target_remains_zero(self):
        for events in ([0, 0], [1, 0]):
            self.assertEqual(capacity_equivalent([2, 1], [1e-20, 1e-20], events, 0.0), 0.0)

    def test_local_roundoff_at_feasible_total_is_accepted(self):
        for scale in (1e-20, 1.0, 1e20):
            target = math.nextafter(scale, math.inf)
            observed = capacity_equivalent([2, 1], [scale, scale], [1, 0], target)
            self.assertEqual(observed, 0.5)

    def test_positive_band_survives_collapsed_binary64_window(self):
        result = band_mask([2, 1], [1, 1], 0.5, 2.0 ** -54)
        np.testing.assert_array_equal(result, [True, True])
        result = band_mask([2, 1], [1e-320, 1e-320], 0.0, 1e-20)
        np.testing.assert_array_equal(result, [True, False])

    def test_unrepresentable_total_or_contact_mass_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError, 'underflows'):
            allocate([2, 1], [5e-324, 5e-324], 0.25)
        with self.assertRaisesRegex(ValueError, 'overflows'):
            allocate([2, 1], [1e308, 1e308], 0.25)

    def test_unrepresentable_probability_does_not_skip_rich_priority(self):
        with self.assertRaisesRegex(ValueError, 'block probability underflows'):
            sector_fixed_allocate([2, 0, 3], [0, 3, 1], [1e100, 1e100, 1e-300],
                                  0.5, ['A', 'B', 'B'])


if __name__ == '__main__':
    unittest.main()
