# validation.md — การตรวจสอบผลลัพธ์ (Lab 05)

> ทุกค่าในคอลัมน์ **Observed** คัดลอกมาจากผลรันจริงใน `docs/run_output.txt`
> (สร้างด้วย `scripts/run_cases.ps1`) ไม่ได้พิมพ์จากค่าที่คาดเดา

---

## 1) สภาพแวดล้อมที่ใช้รัน

| รายการ | ค่า |
|---|---|
| วันที่รัน | 15 ธ.ค. 2569 |
| Python | 3.15.2 |
| matplotlib | 3.11.2 |
| คำสั่งรันเคสทั้งหมด | `powershell -ExecutionPolicy Bypass -File scripts\run_cases.ps1` |
| คำสั่งรันเดี่ยว | `python -m src.cli --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-2` |
| ชุดทดสอบอัตโนมัติ | `python -m unittest discover -s tests -v` → **40 tests OK** |
| Commit ที่รัน | `184dde0` (`fix: harden solver, bound curve points and flag cutoff from review`) |

## 2) ตารางผลการทดสอบ

| Case | อินพุต / เงื่อนไข | Expected (คำนวณมือ) | Observed (ผลรันจริง) | PASS/FAIL |
|---|---|---|---|---|
| **J1** | IDSS 8 mA, VP −4 V, VGS = 0 V | ID = IDSS = 8.000 mA | `จุดที่ตรวจ: VGS 0.000 V / ID 8.000 mA / OK` | **PASS** |
| **J2** | IDSS, VP เดิม, VGS = VP = −4 V | Cutoff → ID = 0.000 mA (ไม่ error) | `ID 0.000 mA` + `สถานะ: CUTOFF (VGS <= VP)` + exit 0 | **PASS** |
| **J3** | IDSS, VP เดิม, VGS = −2 V | ID = 8(1 − 0.5)² = 2.000 mA | `ID 2.000 mA` (แถว −2.00 และจุดที่ตรวจ) | **PASS** |
| **J4** | VDD 15, RD 2 kΩ, RS 1 kΩ, IDSS 8 mA, VP −4 V | IDQ 2.000 mA, VGSQ −2.000 V, VDSQ 9.000 V, VALID | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `VALID (Saturation)` | **PASS** |
| **J5** | เหมือน J4 แต่ VDD = 6 V | รากเดิม 2.000 mA แต่ VDSQ = 0.000 V < VGS−VP = 2.000 V → WARNING | `IDQ = 2.000 mA`, `VDSQ = 0.000 V`, `STATUS: WARNING` + `ต้องมี VDS >= 2.000 V` | **PASS** |
| **J6a** | VP = +4 V | Error "VP ต้องติดลบ", exit ≠ 0 | `ข้อผิดพลาด: VP ต้องติดลบ (N-channel JFET)`, `exit_code = 2` | **PASS** |
| **J6b** | VGS = +1 V | Error นอกขอบเขตแบบจำลอง, exit ≠ 0 | `ข้อผิดพลาด: VGS > 0 อยู่นอกขอบเขตแบบจำลอง`, `exit_code = 2` | **PASS** |
| **J7** | ใช้รูป `--vp -4` (เว้นวรรค) | ต้องได้ผลเหมือน J4 | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, exit 0 | **PASS** |
| **X1** | RS = 0 (กรณีขอบ) | VGSQ 0, IDQ = IDSS = 8.000 mA, VDSQ = 15 − 8·2 = −1.000 V → WARNING | `IDQ = 8.000 mA`, `VGSQ = 0.000 V`, `VDSQ = -1.000 V`, `WARNING: VDS ติดลบ (-1.000 V)` | **PASS** |

สรุป: **PASS 9/9** (ไม่มี FAIL)

## 3) การคำนวณอ้างอิงด้วยมือ

### 3.1 Transfer Model — Case J3 (VGS = −2 V)

```
ID = IDSS · (1 − VGS/VP)²
   = 8 mA · (1 − (−2 V)/(−4 V))²
   = 8 mA · (1 − 0.5)²
   = 8 mA · 0.25
   = 2.000 mA
```

**ผลจากมือ:** 2.000 mA   **ผลจากโปรแกรม:** 2.000 mA   **ตรงกัน:** ใช่

### 3.2 Self-Bias Q-Point — Case J4 (VDD 15, RD 2 kΩ, RS 1 kΩ)

```
VGS = −ID · RS = −ID · 1
ID  = 8 · (1 − (−ID)/(−4))² = 8 · (1 − ID/4)²
    = 8 · (1 − ID/2 + ID²/16)
    = 8 − 4·ID + 0.5·ID²
⇒ 0.5·ID² − 5·ID + 8 = 0
⇒ ID² − 10·ID + 16 = 0
⇒ ID = (10 ± √(100 − 64)) / 2 = (10 ± 6) / 2

รากที่แก้ได้: ID = 8.000 mA หรือ ID = 2.000 mA
รากที่เลือก: ID = 2.000 mA  เพราะ VGS = −2.000 V อยู่ในช่วง [−4, 0]
             (อีกรากให้ VGS = −8.000 V ซึ่ง < VP = −4 V → อยู่นอกขอบเขตฟิสิกส์)

VDS = VDD − ID(RD + RS) = 15 − 2(2 + 1) = 9.000 V
ตรวจ Saturation: VDS ≥ VGS − VP → 9.000 ≥ (−2) − (−4) = 2.000  ✅
```

**ผลจากมือ:** IDQ 2.000 mA / VGSQ −2.000 V / VDSQ 9.000 V / VALID
**ผลจากโปรแกรม:** ตรงกันทุกค่า

**โปรแกรมเลือกรากทางฟิสิกส์อย่างไร:** แทนที่จะแก้สูตรกำลังสองตรง ๆ (ซึ่งให้ราก 2 ค่า
และอาจเกิด catastrophic cancellation เมื่อ RS หรือ VP เล็กมาก) โปรแกรมใช้ **bisection**
บนช่วง `ID ∈ [0, min(IDSS, |VP|/RS)]` ซึ่งเทียบเท่ากับการจำกัด `VGS ∈ [VP, 0]`
ทำให้รากที่ได้อยู่ในช่วงทางฟิสิกส์เสมอ — ที่ `ID = |VP|/RS` จะได้ `VGS = VP` (ID = 0)
และที่ `ID = IDSS` จะได้ `VGS = 0` ดังนั้นฟังก์ชัน residual เปลี่ยนเครื่องหมายในช่วงนี้แน่นอน

### 3.3 Case J5 (VDD = 6 V) — ทำไมต้องเป็น WARNING

```
สมการกำลังสองไม่ขึ้นกับ VDD → IDQ ยังเป็น 2.000 mA เท่าเดิม
VDS = 6 − 2(2 + 1) = 0.000 V
เงื่อนไข Saturation ต้องมี VDS ≥ VGS − VP = 2.000 V
0.000 ≥ 2.000 → เท็จ
⇒ วงจรอยู่ในย่าน Triode/Ohmic ซึ่งแบบจำลอง Shockley ไม่ครอบคลุม
⇒ โปรแกรมรายงาน WARNING (ไม่ใช่ Q-point ที่ใช้ได้)
```

## 4) เคส Warning — โปรแกรมแจ้งอะไร

| Case | เงื่อนไขที่ทำให้โมเดลใช้ไม่ได้ | ข้อความที่โปรแกรมแสดง | เหมาะสมหรือไม่ |
|---|---|---|---|
| J5 | VDS < VGS − VP | `WARNING: ไม่ผ่านเงื่อนไข Saturation: ต้องมี VDS >= 2.000 V แต่ได้ VDS = 0.000 V` | เหมาะสม — บอกทั้งเงื่อนไขที่ขาดและค่าจริง |
| X1 | VDS ติดลบ (RS = 0 ทำให้ ID = IDSS) | `WARNING: VDS ติดลบ (-1.000 V) — จุดทำงานนี้เป็นไปไม่ได้ทางฟิสิกส์` + `ต้องมี VDS >= 4.000 V` | เหมาะสม — ไม่ crash และไม่รายงานว่าสำเร็จ |
| J6a | VP ≥ 0 | `ข้อผิดพลาด: VP ต้องติดลบ (N-channel JFET)` (exit 2) | เหมาะสม — ปฏิเสธก่อนคำนวณ |
| J6b | VGS > 0 | `ข้อผิดพลาด: VGS > 0 อยู่นอกขอบเขตแบบจำลอง` (exit 2) | เหมาะสม |
| (เพิ่ม) | IDQ ≈ 0 (RS ใหญ่มาก เช่น 1e6 kΩ) | `STATUS: CUTOFF` + `IDQ ≈ 0 (3.997e-06 mA)` | เหมาะสม — ไม่รายงาน VALID ทั้งที่กระแสเป็นศูนย์ |

## 5) สรุปผล

- จำนวนเคสที่ PASS: **9 / 9**
- เคสที่ FAIL: ไม่มี
- ข้อจำกัดของแบบจำลอง (ระบุใน README): DC, อุดมคติ, Shockley ใช้ได้เฉพาะ `VP ≤ VGS ≤ 0`,
  ต้องผ่าน `VDS ≥ VGS − VP`; ไม่มี temperature effect / device tolerance / AC analysis

### 6) ปัญหาที่พบจากการรันจริงแล้วแก้ (พร้อม test ที่ล้มก่อนแก้)

| # | อาการ | Input ที่ทำให้เกิด | การแก้ | Test |
|---|---|---|---|---|
| 1 | พิมพ์ `VGSQ = -0.000 V` | `--rs 0` | ใช้ `_fmt3()` กลบศูนย์ติดลบ | `test_zero_volts_is_not_negative_zero` |
| 2 | `--vgs` ไม่รายงานสถานะของจุดนั้น (CUTOFF หายไป) | `--vgs=-4` | เพิ่มบล็อก "จุดที่ตรวจ (VGS)" | `test_vgs_point_reports_cutoff_status` |
| 3 | ตารางว่างเมื่อ `|VP| < 0.25 V` | `--vp=-0.2` | บังคับให้มีจุดปลาย `VP` และ `0` เสมอ | `test_tiny_vp_table_not_empty` |
| 4 | สร้างจุดกราฟไม่จำกัด (ค้าง/OOM) เมื่อ `|VP|` ใหญ่ | `--vp=-1e7` | จำกัดจำนวนช่วง 40..2000 | `test_huge_vp_is_bounded` |
| 5 | `ZeroDivisionError`/`nan` เมื่อ VP หรือ RS เล็กมาก | `--vp=-1e-200`, `--rs=1e-300` | เปลี่ยน solver เป็น bisection + guard overflow | `test_underflow_vp_does_not_crash`, `test_tiny_vp_is_finite_and_positive` |
| 6 | Q-point ผิดเป็น 0 mA (false success) เมื่อ RS เล็กมาก | `--rs=1e-160` | bisection ในช่วงที่รับประกันราก | `test_rs_near_zero_is_close_to_idss` |
| 7 | IDQ≈0 แต่รายงาน VALID | `--rs=1000000` | กฎ `IDQ ≤ 1e-6·IDSS → CUTOFF` | `test_huge_rs_enters_cutoff` |
