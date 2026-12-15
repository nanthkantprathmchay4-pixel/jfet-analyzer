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
| ชุดทดสอบอัตโนมัติ | `python -m unittest discover -s tests -v` → **30 tests OK** |
| Commit ที่รัน | `97ec4ff` (โค้ด) |

## 2) ตารางผลการทดสอบ

| Case | อินพุต / เงื่อนไข | Expected (คำนวณมือ) | Observed (ผลรันจริง) | PASS/FAIL |
|---|---|---|---|---|
| **J1** | IDSS = 8 mA, VP = −4 V, VGS = 0 V | ID = IDSS = 8.000 mA | `ID = 8.000 mA` (แถว VGS 0.00) | **PASS** |
| **J2** | IDSS, VP เดิม, VGS = VP = −4 V | Cutoff → ID = 0.000 mA | `0.000` ที่ VGS −4.00 (ไม่มี error, exit 0) | **PASS** |
| **J3** | IDSS, VP เดิม, VGS = −2 V | ID = 8(1 − 0.5)² = 2.000 mA | `2.000` ที่ VGS −2.00 | **PASS** |
| **J4** | VDD 15, RD 2 kΩ, RS 1 kΩ, IDSS 8 mA, VP −4 V | IDQ 2.000 mA, VGSQ −2.000 V, VDSQ 9.000 V, VALID | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `VALID (Saturation)` | **PASS** |
| **J5** | เหมือน J4 แต่ VDD = 6 V | รากเดิม 2.000 mA แต่ VDSQ = 0.000 V < VGS−VP = 2.000 V → WARNING | `IDQ = 2.000 mA`, `VDSQ = 0.000 V`, `STATUS: WARNING`, `ไม่ผ่านเงื่อนไข Saturation: ต้องมี VDS >= 2.000 V` | **PASS** |
| **J6a** | VP = +4 V | Error "VP ต้องติดลบ", exit ≠ 0 | `ข้อผิดพลาด: VP ต้องติดลบ (N-channel JFET)`, `exit_code = 2` | **PASS** |
| **J6b** | VGS = +1 V | Error นอกขอบเขตแบบจำลอง, exit ≠ 0 | `ข้อผิดพลาด: VGS > 0 อยู่นอกขอบเขตแบบจำลอง`, `exit_code = 2` | **PASS** |
| **X1** | RS = 0 (กรณีขอบ) | VGSQ = 0, IDQ = IDSS = 8.000 mA, VDSQ = 15 − 8·2 = −1.000 V → WARNING | `IDQ = 8.000 mA`, `VGSQ = 0.000 V`, `VDSQ = -1.000 V`, `WARNING: VDS ติดลบ` | **PASS** |

สรุป: **PASS 8/8** (ไม่มี FAIL)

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
**ผลจากโปรแกรม:** ตรงกันทุกค่า (โปรแกรมพิมพ์รากทั้งสองพร้อมเหตุผลการปฏิเสธ)

### 3.3 Case J5 (VDD = 6 V) — ทำไมต้องเป็น WARNING

```
สมการกำลังสองไม่ขึ้นกับ VDD → รากยังเป็น 2.000 mA เท่าเดิม
VDS = 6 − 2(2 + 1) = 0.000 V
เงื่อนไข Saturation ต้องมี VDS ≥ VGS − VP = 2.000 V
0.000 ≥ 2.000 → เท็จ
⇒ วงจรอยู่ในย่าน Triode/Ohmic ซึ่งแบบจำลอง Shockley ไม่ครอบคลุม
⇒ โปรแกรมต้องรายงาน WARNING (ไม่ใช่ Q-point ที่ใช้ได้)
```

## 4) เคส Warning — โปรแกรมแจ้งอะไร

| Case | เงื่อนไขที่ทำให้โมเดลใช้ไม่ได้ | ข้อความที่โปรแกรมแสดง | เหมาะสมหรือไม่ |
|---|---|---|---|
| J5 | VDS < VGS − VP | `WARNING: ไม่ผ่านเงื่อนไข Saturation: ต้องมี VDS >= 2.000 V แต่ได้ VDS = 0.000 V` | เหมาะสม — บอกทั้งเงื่อนไขที่ขาดและค่าจริง |
| X1 | VDS ติดลบ (RS = 0 ทำให้ ID = IDSS) | `WARNING: VDS ติดลบ (-1.000 V) — จุดทำงานนี้เป็นไปไม่ได้ทางฟิสิกส์` + `ต้องมี VDS >= 4.000 V` | เหมาะสม — ไม่ crash และไม่รายงานว่าสำเร็จ |
| J6a | VP ≥ 0 | `ข้อผิดพลาด: VP ต้องติดลบ (N-channel JFET)` (exit 2) | เหมาะสม — ปฏิเสธก่อนคำนวณ |
| J6b | VGS > 0 | `ข้อผิดพลาด: VGS > 0 อยู่นอกขอบเขตแบบจำลอง` (exit 2) | เหมาะสม |

## 5) สรุปผล

- จำนวนเคสที่ PASS: **8 / 8**
- เคสที่ FAIL: ไม่มี
- ข้อจำกัดของแบบจำลองที่ต้องแจ้งใน README: DC, อุดมคติ, Shockley ใช้ได้เฉพาะ `VP ≤ VGS ≤ 0`, ต้องผ่าน `VDS ≥ VGS − VP`; ไม่มี temperature effect / device tolerance / AC analysis
- ข้อสังเกตจากการรันจริง: โปรแกรมเคยพิมพ์ `VGSQ = -0.000 V` กรณี RS = 0 → แก้โดย `_fmt3()` และเพิ่ม test `test_zero_volts_is_not_negative_zero` (RED→GREEN) ก่อนแก้
