# tests/test_cli.py
import contextlib
import io
import unittest

from src.cli import main


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue() + err.getvalue()


BASE = ["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"]


class TestCli(unittest.TestCase):
    def test_j4_prints_q_point_and_valid(self):  # AC-04 / AC-08
        code, out = run(BASE + ["--vgs", "-2"])
        self.assertEqual(code, 0)
        self.assertIn("2.000", out)
        self.assertIn("-2.000", out)
        self.assertIn("9.000", out)
        self.assertIn("VALID", out)

    def test_j5_prints_numbers_plus_warning(self):  # AC-05
        code, out = run(["--idss", "8", "--vp", "-4", "--vdd", "6", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 0)
        self.assertIn("0.000", out)
        self.assertIn("WARNING", out)
        self.assertIn("Saturation", out)

    def test_invalid_vp_exits_2_with_thai_message(self):  # AC-06
        code, out = run(["--idss", "8", "--vp", "4", "--vdd", "15", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 2)
        self.assertIn("VP ต้องติดลบ", out)
        self.assertNotIn("Traceback", out)

    def test_offgrid_vgs_appears_in_table(self):  # Review Focus 3
        code, out = run(BASE + ["--vgs", "-2.37"])
        self.assertEqual(code, 0)
        self.assertIn("-2.37", out)

    def test_three_decimals_everywhere(self):  # NFR-04
        _, out = run(BASE)
        self.assertIn("2.000", out)
        self.assertIn("9.000", out)

    def test_writes_plot_file(self):  # AC-08 / Review Focus 5
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()
            os.chdir(tmp)
            try:
                code, out = run(BASE)
                self.assertEqual(code, 0)
                self.assertTrue(os.path.isfile(os.path.join("outputs", "transfer_curve.png")))
                self.assertIn("transfer_curve.png", out)
            finally:
                os.chdir(previous)

    def test_zero_volts_is_not_negative_zero(self):  # X1 (real run found -0.000)
        code, out = run(["--idss", "8", "--vp=-4", "--vdd", "15", "--rd", "2", "--rs", "0"])
        self.assertEqual(code, 0)
        self.assertIn("VGSQ = 0.000 V", out)
        self.assertNotIn("-0.000", out)

    def test_vgs_point_reports_cutoff_status(self):  # review I5 / AC-02
        code, out = run(BASE + ["--vgs", "-4"])
        self.assertEqual(code, 0)
        self.assertIn("CUTOFF", out)

    def test_tiny_vp_table_not_empty(self):  # review I6
        code, out = run(["--idss", "8", "--vp=-0.2", "--vdd", "15", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 0)
        self.assertIn("-0.20", out)

    def test_tiny_negative_vds_is_not_called_negative(self):  # review M9
        code, out = run(["--idss", "8", "--vp=-4", "--vdd", "5.9999", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 0)
        self.assertNotIn("ติดลบ", out)
        self.assertIn("Saturation", out)

    def test_space_form_negative_values(self):  # Review Focus 1 at CLI level
        code, _ = run(["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
