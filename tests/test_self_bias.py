# tests/test_self_bias.py
import math
import unittest

from src.self_bias import (
    REGION_CUTOFF,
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

    def test_rs_near_zero_is_close_to_idss(self):  # review C4
        r = solve_self_bias(8.0, -4.0, 15.0, 2.0, 1e-160)
        self.assertAlmostEqual(r.idq_ma, 8.0, places=6)
        self.assertEqual(r.region, REGION_WARNING)  # VDS = 15 - 16 < 0

    def test_huge_rs_enters_cutoff(self):  # review I8
        r = solve_self_bias(8.0, -4.0, 15.0, 2.0, 1e6)
        self.assertEqual(r.region, REGION_CUTOFF)
        self.assertLess(r.idq_ma, 1e-3)

    def test_underflow_vp_does_not_crash(self):  # review C2/C3
        for vp_v in (-1e-162, -1e-200):
            r = solve_self_bias(8.0, vp_v, 15.0, 2.0, 1.0)
            self.assertTrue(math.isfinite(r.idq_ma))
            self.assertTrue(math.isfinite(r.vdsq_v))

    def test_tiny_vp_is_finite_and_positive(self):  # review C3
        r = solve_self_bias(8.0, -1e-160, 15.0, 2.0, 1.0)
        self.assertTrue(math.isfinite(r.idq_ma))
        self.assertGreater(r.idq_ma, 0.0)

    def test_tiny_vp_magnitude_does_not_crash(self):  # Review Focus 2
        r = solve_self_bias(8.0, -0.001, 15.0, 2.0, 1.0)
        self.assertTrue(math.isfinite(r.idq_ma))
        self.assertTrue(math.isfinite(r.vgsq_v))
        self.assertTrue(math.isfinite(r.vdsq_v))
        self.assertIn(r.region, (REGION_VALID, REGION_WARNING))


if __name__ == "__main__":
    unittest.main()
