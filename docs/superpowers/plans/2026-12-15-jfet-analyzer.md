# jfet-analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CLI ที่รับพารามิเตอร์ N-channel JFET แล้วคำนวณ Transfer Curve, หา Q-point ของ Self-Bias, ตรวจ Operating Region และบันทึกกราฟ พร้อม Warning เมื่อแบบจำลองใช้ไม่ได้

**Architecture:** แยก 3 ชั้นตามลำดับการสอน — `validate.py` (แปลง+ตรวจ input) → `jfet_model.py` (Shockley) → `self_bias.py` (แก้สมการกำลังสอง เลือกราก) แล้ว `cli.py` ประกอบทั้งหมด พิมพ์ตาราง และบันทึก PNG (Agg). แต่ละชั้นทดสอบแยกได้ ไม่มี state ร่วม

**Tech Stack:** Python 3.15 (stdlib: `argparse`, `math`, `unittest`, `dataclasses`) + `matplotlib` 3.11 — ไม่มี dependency อื่น

**Spec:** `docs/design.md`

## Global Constraints

- หน่วยทั้งระบบ: **mA + kΩ + V** (mA × kΩ = V) — ตัวแปรต้องมี suffix หน่วย (`idss_ma`, `vp_v`, `rd_kohm`, `id_ma`, `vds_v`)
- `VP` ต้อง `< 0`; `IDSS > 0`; `VDD > 0`; `RD >= 0`; `RS >= 0`
- ทศนิยม **3 ตำแหน่ง** ทุกค่าที่พิมพ์; ข้อความผู้ใช้เป็น **ภาษาไทย**
- exit code: error = **2**, warning/normal = **0**; ห้ามหลุด traceback
- ห้ามเรียกเครือข่าย, ห้าม `random`, ห้าม `plt.show()`
- รันทดสอบ: `python -m unittest discover -s tests -v`
- ค่าอ้างอิงที่ต้องได้: AC-04 → `2.000 / -2.000 / 9.000 VALID`; AC-05 → `VDSQ 0.000 + WARNING`

## Review Focus

อินพุต/ภาวะที่ spec ไม่ได้พูดถึงแต่มีโอกาสทำให้ผู้ใช้เจอปัญหามากที่สุด (มี test ผูกใน Task ที่รับผิดชอบ):

1. **ค่า option ติดลบ** (`--vp -4`) ถูก argparse ตีความเป็น flag → ต้องรับได้ทั้ง `--vp -4` และ `--vp=-4` (Task 1)
2. **`VP` ที่มีขนาดเล็กมาก** (เช่น `-0.001`) ทำให้พจน์ `IDSS·RS²/VP²` ใหญ่ผิดปกติและ discriminant เพี้ยน → ต้องไม่ crash และไม่คืน NaN (Task 3)
3. **`VGS` ที่ไม่อยู่บนกริด 0.5 V** (เช่น `-2.37`) → ต้องมีแถวของค่านั้นในตาราง ไม่ใช่หายไป (Task 2/4)
4. **`IDSS` น้อยมาก** (เช่น `0.001 mA`) → epsilon ตัดสิน "ID ≈ 0" ต้องเป็นสัดส่วน `1e-6·IDSS` ไม่ใช่ค่าคงที่ (Task 2/3)
5. **รันจาก CWD อื่น** (เช่น จากโฟลเดอร์แม่) → path ของ `outputs/` ต้องสัมพันธ์กับ CWD และไม่พังเมื่อโฟลเดอร์ยังไม่มี (Task 5)

---

### Task 1: Input parsing & validation

**Files:**
- Create: `src/__init__.py` (ว่าง), `src/validate.py`
- Test: `tests/test_validate.py`

**Interfaces:**
- Produces: `class InputError(ValueError)`; `@dataclass(frozen=True) class Params` (ฟิลด์ `idss_ma: float`, `vp_v: float`, `vdd_v: float`, `rd_kohm: float`, `rs_kohm: float`, `vgs_v: float | None`); `parse_inputs(argv: Sequence[str]) -> Params`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
# tests/test_validate.py
import unittest
from src.validate import parse_inputs, InputError

BASE = ["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"]

class TestParseInputs(unittest.TestCase):
    def test_parses_all_fields(self):
        p = parse_inputs(BASE)
        self.assertEqual((p.idss_ma, p.vp_v, p.vdd_v, p.rd_kohm, p.rs_kohm),
                         (8.0, -4.0, 15.0, 2.0, 1.0))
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
```

- [ ] **Step 2: รันให้เห็นว่าล้มเหลว**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_validate -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.validate'`

- [ ] **Step 3: เขียน `src/validate.py` ให้น้อยที่สุดที่ผ่าน**

ใช้ `argparse.ArgumentParser(add_help=True)` กับ `type=float`; ตั้ง `prog="jfet-analyzer"`. แปลง `SystemExit` ของ argparse (missing/bad type/`-h`) เป็น `InputError` ด้วย `try/except SystemExit` แล้ว raise ข้อความไทย. ตรวจช่วงตาม Global Constraints หลัง parse. ไฟล์ `src/__init__.py` สร้างเป็นไฟล์ว่าง

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_validate -v`
Expected: 7 tests OK

- [ ] **Step 5: Commit**

```bash
git add src/__init__.py src/validate.py tests/test_validate.py
git commit -m "feat: add CLI input parsing and validation"
```

---

### Task 2: Transfer model (Shockley)

**Files:**
- Create: `src/jfet_model.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Consumes: ไม่มี (ฟังก์ชันบริสุทธิ์)
- Produces: `transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float`; `transfer_curve(idss_ma: float, vp_v: float, step_v: float = 0.1) -> list[tuple[float, float]]` (คืน `(vgs_v, id_ma)` เรียงจาก `VP` → `0`, มีจุดปลายทั้งสองเสมอ); `table_rows(idss_ma: float, vp_v: float, step_v: float = 0.5, extra_vgs: float | None = None) -> list[tuple[float, float]]`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
# tests/test_jfet_model.py
import unittest
from src.jfet_model import transfer_current, transfer_curve, table_rows

class TestTransferCurrent(unittest.TestCase):
    def test_j1_vgs_zero_gives_idss(self):          # J1 / AC-01
        self.assertAlmostEqual(transfer_current(8.0, -4.0, 0.0), 8.0)

    def test_j2_vgs_at_vp_gives_zero(self):          # J2 / AC-02
        self.assertEqual(transfer_current(8.0, -4.0, -4.0), 0.0)

    def test_j3_vgs_half_vp(self):                   # J3 / AC-03
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -2.0), 2.0)

    def test_below_vp_is_cutoff(self):
        self.assertEqual(transfer_current(8.0, -4.0, -5.0), 0.0)

    def test_positive_vgs_rejected(self):            # AC-07 backstop
        with self.assertRaises(ValueError):
            transfer_current(8.0, -4.0, 0.5)

    def test_tiny_idss_is_not_zero(self):            # Review Focus 4
        self.assertAlmostEqual(transfer_current(0.001, -4.0, 0.0), 0.001)

class TestTransferCurve(unittest.TestCase):
    def test_endpoints_and_ordering(self):           # AC-08 support
        curve = transfer_curve(8.0, -4.0)
        self.assertAlmostEqual(curve[0][0], -4.0)
        self.assertAlmostEqual(curve[-1][0], 0.0)
        self.assertAlmostEqual(curve[-1][1], 8.0)
        self.assertEqual([round(v, 6) for v, _ in curve], sorted(v for v, _ in curve))

    def test_table_has_every_half_volt_and_offsets(self):   # Review Focus 3
        rows = table_rows(transfer_curve(8.0, -4.0), extra_vgs=-2.37)
        vgs_values = [round(v, 6) for v, _ in rows]
        self.assertIn(-4.0, vgs_values)
        self.assertIn(0.0, vgs_values)
        self.assertIn(-2.0, vgs_values)
        self.assertIn(-2.37, vgs_values)
```

- [ ] **Step 2: รันให้เห็นว่าล้มเหลว**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_jfet_model -v`
Expected: FAIL — `No module named 'src.jfet_model'`

- [ ] **Step 3: เขียน `src/jfet_model.py` ให้น้อยที่สุดที่ผ่าน**

`transfer_current`: `if vgs_v > 0: raise ValueError("VGS > 0 อยู่นอกขอบเขตแบบจำลอง")`; `if vgs_v <= vp_v: return 0.0`; คืน `idss_ma * (1 - vgs_v / vp_v) ** 2` (ใช้ `== 0.0` ที่จุด `VP` ได้เพราะ `(1-1)²` เป็นศูนย์พอดี). `transfer_curve`: สร้างด้วย `int(round(abs(vp_v)/step_v))` ช่วง แล้วบังคับให้จุดแรกเป็น `vp_v` และจุดสุดท้ายเป็น `0.0`. `table_rows`: กรองจุดที่ `vgs` เป็นพหุคูณของ `step_v` (±1e-9) แล้วแทรกแถว `extra_vgs` ถ้าไม่ซ้ำกับที่มี ตามลำดับ VGS จากน้อยไปมาก

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_jfet_model -v`
Expected: 8 tests OK

- [ ] **Step 5: Commit**

```bash
git add src/jfet_model.py tests/test_jfet_model.py
git commit -m "feat: add JFET transfer characteristic model"
```

---

### Task 3: Self-bias solver + region check

**Files:**
- Create: `src/self_bias.py`
- Test: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: `transfer_current` (Task 2)
- Produces: `@dataclass(frozen=True) class BiasResult` (ฟิลด์ `idq_ma: float`, `vgsq_v: float`, `vdsq_v: float`, `region: str`, `messages: list[str]`, `roots_ma: list[float]`); `solve_self_bias(idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm) -> BiasResult`; ค่าคงที่ `REGION_VALID = "VALID (Saturation)"`, `REGION_WARNING = "WARNING"`, `REGION_CUTOFF = "CUTOFF"`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
# tests/test_self_bias.py
import unittest
from src.self_bias import solve_self_bias, REGION_VALID, REGION_WARNING

class TestSolveSelfBias(unittest.TestCase):
    def test_j4_normal_operating_point(self):        # J4 / AC-04
        r = solve_self_bias(8.0, -4.0, 15.0, 2.0, 1.0)
        self.assertAlmostEqual(r.idq_ma, 2.0, places=9)
        self.assertAlmostEqual(r.vgsq_v, -2.0, places=9)
        self.assertAlmostEqual(r.vdsq_v, 9.0, places=9)
        self.assertEqual(r.region, REGION_VALID)

    def test_j5_low_vdd_warns(self):                 # J5 / AC-05
        r = solve_self_bias(8.0, -4.0, 6.0, 2.0, 1.0)
        self.assertAlmostEqual(r.vdsq_v, 0.0, places=9)
        self.assertEqual(r.region, REGION_WARNING)
        self.assertTrue(any("Saturation" in m for m in r.messages))

    def test_rs_zero_no_division_by_zero(self):      # AC-09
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
        self.assertFalse(r.idq_ma != r.idq_ma)   # not NaN
        self.assertTrue(r.messages)              # ต้องมีคำอธิบาย ไม่ใช่คำตอบเงียบ ๆ
```

- [ ] **Step 2: รันให้เห็นว่าล้มเหลว**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_self_bias -v`
Expected: FAIL — `No module named 'src.self_bias'`

- [ ] **Step 3: เขียน `src/self_bias.py` ให้น้อยที่สุดที่ผ่าน**

แก้สมการ `ID = IDSS(1 - VGS/VP)²` กับ `VGS = -ID·RS` ด้วย **bisection** บนช่วง `ID ∈ [0, min(IDSS, |VP|/RS)]` (เทียบเท่า `VGS ∈ [VP, 0]`) 200 รอบ — ได้รากทางฟิสิกส์เสมอ ไม่มี catastrophic cancellation และไม่ต้องเลือกรากภายหลัง. กรณี `RS == 0` คืน `x = IDSS` ตรง ๆ. ป้องกัน overflow ของ residual ด้วย guard `|ratio| > 1e150`. `IDQ <= 1e-6·IDSS` → `REGION_CUTOFF` + message "IDQ ≈ 0". `VDS = VDD - ID·(RD + RS)`; ถ้า `VDS < -5e-4` → `REGION_WARNING` + message "ติดลบ"; ถ้า `VDS < VGS - VP` → `REGION_WARNING` + message ที่ระบุค่าที่ต้องมี (`f"ต้องมี VDS >= {vgs - vp:.3f} V"`)

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_self_bias -v`
Expected: 5 tests OK

- [ ] **Step 5: Commit**

```bash
git add src/self_bias.py tests/test_self_bias.py
git commit -m "feat: add self-bias Q-point solver with region check"
```

---

### Task 4: CLI output (table + Q-point + exit codes)

**Files:**
- Create: `src/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `parse_inputs`, `InputError` (Task 1); `transfer_current`, `transfer_curve`, `table_rows` (Task 2); `solve_self_bias` (Task 3)
- Produces: `main(argv: Sequence[str] | None = None) -> int`; `format_table(rows) -> list[str]` (แต่ละบรรทัด `VGS = -4.00 V  ID = 0.000 mA`); `format_result(result) -> list[str]`

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
# tests/test_cli.py
import contextlib, io, unittest
from src.cli import main

def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue() + err.getvalue()

BASE = ["--idss", "8", "--vp", "-4", "--vdd", "15", "--rd", "2", "--rs", "1"]

class TestCli(unittest.TestCase):
    def test_j4_prints_q_point_and_valid(self):        # AC-04 / AC-08
        code, out = run(BASE + ["--vgs", "-2"])
        self.assertEqual(code, 0)
        self.assertIn("2.000", out)
        self.assertIn("-2.000", out)
        self.assertIn("9.000", out)
        self.assertIn("VALID", out)

    def test_j5_prints_numbers_plus_warning(self):     # AC-05
        code, out = run(["--idss", "8", "--vp", "-4", "--vdd", "6", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 0)
        self.assertIn("0.000", out)
        self.assertIn("WARNING", out)
        self.assertIn("Saturation", out)

    def test_invalid_vp_exits_2_with_thai_message(self):   # AC-06
        code, out = run(["--idss", "8", "--vp", "4", "--vdd", "15", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 2)
        self.assertIn("VP ต้องติดลบ", out)
        self.assertNotIn("Traceback", out)

    def test_offgrid_vgs_appears_in_table(self):       # Review Focus 3
        code, out = run(BASE + ["--vgs", "-2.37"])
        self.assertEqual(code, 0)
        self.assertIn("-2.37", out)

    def test_three_decimals_everywhere(self):          # NFR-04
        _, out = run(BASE)
        self.assertIn("2.000", out)
        self.assertIn("9.000", out)
```

- [ ] **Step 2: รันให้เห็นว่าล้มเหลว**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_cli -v`
Expected: FAIL — `No module named 'src.cli'`

- [ ] **Step 3: เขียน `src/cli.py` ให้น้อยที่สุดที่ผ่าน**

`main`: เรียก `parse_inputs` ใน `try/except InputError` → พิมพ์ `f"ข้อผิดพลาด: {msg}"` ไป stderr แล้ว `return 2`. ถ้าผ่าน: พิมพ์ตารางจาก `table_rows(curve, extra_vgs=params.vgs_v)`, พิมพ์ Q-point 3 ตำแหน่ง, พิมพ์ region + messages, `return 0`. **Task นี้ยังไม่วาดกราฟ** (Task 5 จะมาเติมบรรทัดเรียก `save_plot`). ใช้ `if __name__ == "__main__": raise SystemExit(main())`. ตั้ง `sys.stdout.reconfigure(encoding="utf-8")` แบบมี guard

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_cli -v`
Expected: 5 tests OK

- [ ] **Step 5: Commit**

```bash
git add src/cli.py tests/test_cli.py
git commit -m "feat: add CLI output and exit codes"
```

---

### Task 5: Transfer curve plot (PNG)

**Files:**
- Create: `src/plot.py`
- Modify: `src/cli.py` (แทนที่ guard ด้วยการเรียกจริง)
- Test: `tests/test_plot.py`

**Interfaces:**
- Consumes: `transfer_curve` (Task 2), `BiasResult` (Task 3)
- Produces: `save_plot(curve, result, vgs_marker_v: float | None, outdir: str = "outputs", filename: str = "transfer_curve.png") -> str` (คืน path ที่บันทึก)

- [ ] **Step 1: เขียน test ที่ยังไม่ผ่าน**

```python
# tests/test_plot.py
import os, tempfile, unittest
from src.jfet_model import transfer_curve
from src.self_bias import solve_self_bias
from src.plot import save_plot

class TestSavePlot(unittest.TestCase):
    def test_writes_png_with_expected_size(self):      # AC-08
        with tempfile.TemporaryDirectory() as tmp:
            path = save_plot(transfer_curve(8.0, -4.0), solve_self_bias(8.0, -4.0, 15.0, 2.0, 1.0),
                             None, outdir=tmp)
            self.assertTrue(os.path.isfile(path))
            self.assertGreater(os.path.getsize(path), 5000)

    def test_creates_missing_output_directory(self):   # Review Focus 5
        with tempfile.TemporaryDirectory() as tmp:
            path = save_plot(transfer_curve(8.0, -4.0), solve_self_bias(8.0, -4.0, 15.0, 2.0, 1.0),
                             None, outdir=os.path.join(tmp, "new", "dir"))
            self.assertTrue(os.path.isfile(path))

    def test_axes_have_units_and_q_marker(self):
        import src.plot
        import inspect
        src_code = inspect.getsource(src.plot)
        self.assertIn("VGS (V)", src_code)
        self.assertIn("ID (mA)", src_code)
        self.assertIn("Q", src_code)
```

- [ ] **Step 2: รันให้เห็นว่าล้มเหลว**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_plot -v`
Expected: FAIL — `No module named 'src.plot'`

- [ ] **Step 3: เขียน `src/plot.py` ให้น้อยที่สุดที่ผ่าน**

`matplotlib.use("Agg")` **ก่อน** import `pyplot`; `os.makedirs(outdir, exist_ok=True)`; พล็อตเส้น curve (label `"Transfer Curve (Shockley)"`), marker `"o"` ที่ `(result.vgsq_v, result.idq_ma)` พร้อม annotate `Q`, marker ที่ `vgs_marker_v` ถ้าไม่ `None`; `ax.set_xlabel("VGS (V)")`, `ax.set_ylabel("ID (mA)")`, `ax.grid(True)`, `ax.legend()`; `savefig(path, dpi=150, bbox_inches="tight")` แล้ว `plt.close(fig)`; คืน path

- [ ] **Step 4: รัน test ให้ผ่าน**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: ทุก test OK (ทั้งชุด)

- [ ] **Step 5: Commit**

```bash
git add src/plot.py src/cli.py tests/test_plot.py
git commit -m "feat: save transfer curve plot with Q-point marker"
```

---

### Task 6: Real-run evidence, README, validation

**Files:**
- Modify: `README.md`, `docs/validation.md`
- Create: `docs/run_output.txt` (บันทึก stdout จริงของ 4 คำสั่ง)

**Interfaces:**
- Consumes: `python -m src.cli` (Task 4/5)
- Produces: หลักฐานรันจริงสำหรับ `validation.md`

- [ ] **Step 1: รัน 4 คำสั่งจริงและบันทึก output**

```powershell
$py = ".\.venv\Scripts\python.exe"
$py -m src.cli --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-2  | Tee-Object -Append docs\run_output.txt
$py -m src.cli --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-4  | Tee-Object -Append docs\run_output.txt
$py -m src.cli --idss 8 --vp=-4 --vdd 6  --rd 2 --rs 1             | Tee-Object -Append docs\run_output.txt
$py -m src.cli --idss 8 --vp=4  --vdd 15 --rd 2 --rs 1             | Tee-Object -Append docs\run_output.txt
```

- [ ] **Step 2: ตรวจว่าเลขตรงกับ spec**

Run: `Get-Content docs\run_output.txt`
Expected: เห็น `2.000`, `-2.000`, `9.000`, `VALID` / `0.000` + `WARNING` / `VP ต้องติดลบ` — ถ้าไม่ตรง **หยุดและแก้โค้ดก่อน** ห้ามเขียน validation.md จากค่าที่คาดเดา

- [ ] **Step 3: เติม `docs/validation.md` จาก output จริง**

กรอกตาราง J1–J6 (Expected ที่คำนวณมือ vs Observed จาก `run_output.txt`) + ช่องแทนค่าสมการ 2 กรณี + Commit SHA

- [ ] **Step 4: เขียน README ส่วนติดตั้ง/รัน/ตัวอย่าง Output**

แทน `TODO` ทั้งหมดด้วยคำสั่งจริงที่รันผ่านแล้ว และระบุข้อจำกัดแบบจำลอง (DC, Shockley, `VP ≤ VGS ≤ 0`, ต้องผ่าน Saturation)

- [ ] **Step 5: รันทั้งหมดอีกครั้งแบบสะอาด**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: OK ทุกตัว และ `git status` ไม่มี `__pycache__`/`.venv`

- [ ] **Step 6: Commit**

```bash
git add README.md docs/validation.md docs/run_output.txt outputs/transfer_curve.png
git commit -m "docs: add real-run evidence, validation table and README"
```
