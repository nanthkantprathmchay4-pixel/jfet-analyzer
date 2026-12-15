# tests/test_validate.py
import unittest

from src.validate import parse_inputs, InputError

BASE = ["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"]


class TestParseInputs(unittest.TestCase):
    def test_parses_all_fields(self):
        p = parse_inputs(BASE)
        self.assertEqual(
            (p.idss_ma, p.vp_v, p.vdd_v, p.rd_kohm, p.rs_kohm),
            (8.0, -4.0, 15.0, 2.0, 1.0),
        )
        self.assertIsNone(p.vgs_v)

    def test_accepts_equals_form_for_negative_value(self):
        argv = ["--idss=8", "--vp=-4", "--vdd=15", "--rd=2", "--rs=1", "--vgs=-2"]
        self.assertEqual(parse_inputs(argv).vgs_v, -2.0)

    def test_rejects_positive_vp(self):
        with self.assertRaises(InputError) as ctx:
            parse_inputs(["--idss", "8", "--vp", "4", "--vdd", "15", "--rd", "2", "--rs", "1"])
        self.assertIn("VP ต้องติดลบ", str(ctx.exception))

    def test_rejects_non_numeric(self):
        with self.assertRaises(InputError):
            parse_inputs(["--idss", "abc", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"])

    def test_rejects_missing_required_option(self):
        with self.assertRaises(InputError):
            parse_inputs(["--idss", "8", "--vp", "-4", "--rd", "2", "--rs", "1"])

    def test_rejects_negative_resistance_and_zero_idss(self):
        with self.assertRaises(InputError):
            parse_inputs(["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "-2", "--rs", "1"])
        with self.assertRaises(InputError):
            parse_inputs(["--idss", "0", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"])

    def test_rejects_vgs_above_zero(self):
        with self.assertRaises(InputError) as ctx:
            parse_inputs(BASE + ["--vgs", "1"])
        self.assertIn("VGS > 0", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
