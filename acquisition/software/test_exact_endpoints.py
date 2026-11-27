"""Regressions for ties at binary64 band endpoints and the marginal allocation."""
import math
import unittest
from fractions import Fraction as F

import numpy as np

from acquisition_primitives import allocate, band_mask, capacity_equivalent, selective_allocate, sector_fixed_allocate


class EndpointTests(unittest.TestCase):
    def test_tiny_band_at_interior_block_boundary(self):
        s = [4, 3, 2, 1]
        np.testing.assert_array_equal(band_mask(s, [1]*4, .5, 1e-16), [0, 1, 1, 0])

    def test_whole_band_endpoint_neighbours(self):
        s, w = [4, 3, 2, 1], [1]*4
        for a, mask in [(math.nextafter(.5, 0), [0, 1, 1, 0]),
                        (.5, [0, 1, 1, 0]),
                        (math.nextafter(.5, 1), [1, 1, 1, 1])]:
            np.testing.assert_array_equal(band_mask(s, w, .5, a), mask)

    def test_smallest_band_at_boundary(self):
        a = math.nextafter(0., 1.)
        np.testing.assert_array_equal(band_mask([2, 1], [1, 1], .5, a), [1, 1])

    def test_stop_at_marginal_block(self):
        for scores, weights, q in [([2, 1], [5, 3], .115),
                                   ([2, 1, 0], [5, 3, 2**-90], .115),
                                   ([2, 1, 0], [1., 2**-55, 1.], .5)]:
            units = list(map(F, weights))
            remaining = F(q)*sum(units)
            expected = []
            for w in units:
                mass = min(remaining, w)
                expected.append(float(mass/w))
                remaining -= mass
            np.testing.assert_array_equal(allocate(scores, weights, q), expected)

    def test_pool_and_sector_stop_at_marginal_block(self):
        s, rich, w = [3, 2, 1], [2, 3, 1], [5, 3, 1]
        b = allocate(s, w, .115)
        for ans in [selective_allocate(s, rich, w, .115, [True,True,False]),
                    sector_fixed_allocate(s, rich, w, .115, ['a','a','b'])]:
            np.testing.assert_array_equal(ans, [0., float(F(b[0])*5/3), 0.])

    def test_unrepresentably_small_positive_inverse_rejected(self):
        with self.assertRaisesRegex(ValueError, 'underflows'):
            capacity_equivalent([2, 1], [1e-320, 1e100], [1, 0], 1e-320)

if __name__=='__main__':
    unittest.main()
