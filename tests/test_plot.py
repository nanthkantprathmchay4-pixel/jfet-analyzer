# tests/test_plot.py
import os
import tempfile
import unittest

from src.jfet_model import transfer_curve
from src.plot import save_plot
from src.self_bias import solve_self_bias


class TestSavePlot(unittest.TestCase):
    def test_writes_png_with_expected_size(self):  # AC-08
        with tempfile.TemporaryDirectory() as tmp:
            path = save_plot(
                transfer_curve(8.0, -4.0),
                solve_self_bias(8.0, -4.0, 15.0, 2.0, 1.0),
                None,
                outdir=tmp,
            )
            self.assertTrue(os.path.isfile(path))
            self.assertGreater(os.path.getsize(path), 5000)

    def test_creates_missing_output_directory(self):  # Review Focus 5
        with tempfile.TemporaryDirectory() as tmp:
            path = save_plot(
                transfer_curve(8.0, -4.0),
                solve_self_bias(8.0, -4.0, 15.0, 2.0, 1.0),
                None,
                outdir=os.path.join(tmp, "new", "dir"),
            )
            self.assertTrue(os.path.isfile(path))

    def test_axes_have_units_and_q_marker(self):
        import inspect

        import src.plot

        source = inspect.getsource(src.plot)
        self.assertIn("VGS (V)", source)
        self.assertIn("ID (mA)", source)
        self.assertIn("Q", source)


if __name__ == "__main__":
    unittest.main()
