# tests/test_jfet_model.py
import unittest

from src.jfet_model import transfer_current, transfer_curve, table_rows


class TestTransferCurrent(unittest.TestCase):
    def test_j1_vgs_zero_gives_idss(self):  # J1 / AC-01
        self.assertAlmostEqual(transfer_current(8.0, -4.0, 0.0), 8.0)

    def test_j2_vgs_at_vp_gives_zero(self):  # J2 / AC-02
        self.assertEqual(transfer_current(8.0, -4.0, -4.0), 0.0)

    def test_j3_vgs_half_vp(self):  # J3 / AC-03
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -2.0), 2.0)

    def test_below_vp_is_cutoff(self):
        self.assertEqual(transfer_current(8.0, -4.0, -5.0), 0.0)

    def test_positive_vgs_rejected(self):  # AC-07 backstop
        with self.assertRaises(ValueError):
            transfer_current(8.0, -4.0, 0.5)

    def test_tiny_idss_is_not_zero(self):  # Review Focus 4
        self.assertAlmostEqual(transfer_current(0.001, -4.0, 0.0), 0.001)


class TestTransferCurve(unittest.TestCase):
    def test_endpoints_and_ordering(self):  # AC-08 support
        curve = transfer_curve(8.0, -4.0)
        self.assertAlmostEqual(curve[0][0], -4.0)
        self.assertAlmostEqual(curve[-1][0], 0.0)
        self.assertAlmostEqual(curve[-1][1], 8.0)
        vgs_values = [v for v, _ in curve]
        self.assertEqual(vgs_values, sorted(vgs_values))

    def test_huge_vp_is_bounded(self):  # review C1: ไม่ให้สร้างจุดกราฟจนหน่วยความจำหมด
        self.assertLessEqual(len(transfer_curve(8.0, -1e7)), 2001)

    def test_tiny_vp_still_has_enough_points(self):  # review M13
        self.assertGreaterEqual(len(transfer_curve(8.0, -0.001)), 40)

    def test_table_includes_endpoints_when_vp_off_grid(self):  # review I6
        endpoint_values = [round(v, 6) for v, _ in table_rows(8.0, -0.2)]
        self.assertIn(-0.2, endpoint_values)
        self.assertIn(0.0, endpoint_values)

    def test_table_has_every_half_volt_and_offsets(self):  # Review Focus 3
        rows = table_rows(8.0, -4.0, extra_vgs=-2.37)
        vgs_values = [round(v, 6) for v, _ in rows]
        self.assertIn(-4.0, vgs_values)
        self.assertIn(0.0, vgs_values)
        self.assertIn(-2.0, vgs_values)
        self.assertIn(-2.37, vgs_values)


if __name__ == "__main__":
    unittest.main()
