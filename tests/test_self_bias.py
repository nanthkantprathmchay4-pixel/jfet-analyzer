# tests/test_self_bias.py
import math
import unittest

from src.self_bias import (
    REGION_VALID,
    REGION_WARNING,
    solve_self_bias,
)


class TestSolveSelfBias(unittest.TestCase):
    def test_j4_normal_operating_point(self):  # J4 / AC-04
        r = solve_self_bias(8.0, -4.0, 15.0, 2.0, 1.0)
        self.assertAlmostEqual(r.idq_ma, 2.0, places=9)
        self.assertAlmostEqual(r.vgsq_v, -2.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 9.0, places=9)
        self.assertEqual(r.region, REGION_VALID)

    def test_j5_low_vdd_warns(self):  # J5 / AC-05
        r = solve_self_bias(8.0, -4.0, 6.0, 2.0, 1.0)
        self.assertAlmostEqual(r.vdsq_v, 0.0, places=9)
        self.assertEqual(r.region, REGION_WARNING)
        self.assertTrue(any("Saturation" in m for m in r.messages))

    def test_rs_zero_no_division_by_zero(self):  # AC-09
        r = solve_self_bias(8.0, -4.0, 15.0, 2.0, 0.0)
        self.assertAlmostEqual(r.idq_ma, 8.0, places=9)
        self.assertAlmostEqual(r.vgsq_v, 0.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, -1.0, places=9)
        self.assertEqual(r.region, REGION_WARNING)
        self.assertTrue(any("ติดลบ" in m for m in r.messages))

    def test_reports_both_roots_and_keeps_physical_one(self):
        r = solve_self_bias(8.0, -4.0, 15.0, 2.0, 1.0)
        self.assertEqual(sorted(round(x, 6) for x in r.roots_ma), [2.0, 8.0])

    def test_tiny_vp_magnitude_does_not_crash(self):  # Review Focus 2
        r = solve_self_bias(8.0, -0.001, 15.0, 2.0, 1.0)
        self.assertTrue(math.isfinite(r.idq_ma))
        self.assertTrue(math.isfinite(r.vgsq_v))
        self.assertTrue(math.isfinite(r.vdsq_v))
        self.assertIn(r.region, (REGION_VALID, REGION_WARNING))


if __name__ == "__main__":
    unittest.main()
