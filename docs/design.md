# design.md — Requirements & Architecture (Lab 05 · jfet-analyzer)

> ที่มา: `docs/ideas.md` (เขียนเองก่อนใช้ AI) + การตัดสินใจ Q1–Q3 ใน Step 2
> ขอบเขต: N-channel JFET, DC Transfer Characteristic (Shockley) และ DC Self-Bias เท่านั้น

---

## 1) Problem Statement

- **ผู้ใช้:** นักศึกษาวิศวกรรมไฟฟ้าชั้นปีที่ 2 ที่เรียน Engineering Electronics
- **ปัญหา:** คำนวณ Q-point ของวงจร Self-Bias ด้วยมือต้องแก้สมการกำลังสองและตรวจเงื่อนไขหลายขั้น เสี่ยงเลือกรากผิดและลืมตรวจ Saturation; วาดกราฟ Transfer Curve ด้วยมือช้าและตรวจย้อนยาก
- **ประโยชน์:** ได้เครื่องมือ CLI ที่คำนวณ + พล็อต + ตรวจย่านการทำงาน และให้ผลที่ตรวจเทียบกับการคำนวณมือได้

## 2) Functional Requirements

| ID | ความต้องการ | Input | Output |
|---|---|---|---|
| FR-01 | รับพารามิเตอร์ผ่าน CLI คำสั่งเดียว: `--idss --vp --vdd --rd --rs` และ `--vgs` (ไม่บังคับ) | ตัวเลข + หน่วยตาม §6.1 | ค่าที่แปลง/ตรวจแล้ว หรือข้อความ error |
| FR-02 | ตรวจสอบความถูกต้องของ input ก่อนคำนวณ (ชนิดข้อมูล, ช่วงค่า) | ค่าดิบจาก CLI | ข้อความ error ภาษาไทยระบุช่องที่ผิด + exit code ≠ 0 |
| FR-03 | คำนวณ `ID(VGS)` ด้วย Shockley ในช่วง `VP ≤ VGS ≤ 0`; `VGS ≤ VP` → Cutoff (ID = 0); `VGS > 0` → ปฏิเสธ (นอกขอบเขต) | `IDSS`, `VP`, `VGS` | `ID` (mA) หรือสถานะ Cutoff / error |
| FR-04 | สร้าง Transfer Curve ตั้งแต่ `VP` ถึง `0 V` และบันทึกเป็น `outputs/transfer_curve.png` พร้อมชื่อแกน+หน่วย และจุด Q | `IDSS`, `VP`, (`VGS` ถ้ามี) | ไฟล์ PNG |
| FR-05 | แก้สมการ Self-Bias ร่วม Shockley โดยหาคำตอบในช่วง `VP ≤ VGS ≤ 0` แล้วรายงาน `IDQ, VGSQ, VDSQ` | `VDD, RD, RS, IDSS, VP` | ตัวเลข 3 ตำแหน่ง + สถานะการทำงาน |
| FR-06 | ตัดสิน Operating Region ด้วย `VDS ≥ VGS − VP` และแสดง VALID / WARNING ตาม §7.3 | ผลจาก FR-05 | สถานะ + ข้อความอธิบาย |
| FR-07 | พิมพ์ตารางตัวเลข `VGS → ID` ลงจอ (ช่วงละ 0.5 V) และค่าที่ `--vgs` ถ้าระบุ | ผลจาก FR-03, FR-05 | ตารางบน stdout |

## 3) Non-functional Requirements

| ID | ความต้องการ | ตรวจสอบได้อย่างไร |
|---|---|---|
| NFR-01 | รันซ้ำด้วย input เดิมได้ผลเดิมทุกหลัก (ไม่มี random / ไม่ขึ้นกับเวลา) | รัน 2 ครั้งแล้ว diff output |
| NFR-02 | ทำงานออฟไลน์ ไม่เรียกเครือข่าย | ตัดเน็ตแล้วรัน |
| NFR-03 | input ผิดต้องไม่ crash ด้วย traceback: ข้อความภาษาไทย + exit code ≠ 0 | ป้อน `--vp 4` และ `--idss abc` |
| NFR-04 | ตัวเลขผลลัพธ์แสดงทศนิยม 3 ตำแหน่งสม่ำเสมอทั้งระบบ | อ่าน output |

## 4) Acceptance Criteria

| ID | Input / เงื่อนไข | Expected Behavior |
|---|---|---|
| AC-01 | `IDSS = 8, VP = −4, VGS = 0` | `ID = 8.000 mA` |
| AC-02 | `IDSS = 8, VP = −4, VGS = −4` | `ID = 0.000 mA` + สถานะ CUTOFF (ไม่ error) |
| AC-03 | `IDSS = 8, VP = −4, VGS = −2` | `ID = 2.000 mA` |
| AC-04 | `VDD = 15, RD = 2, RS = 1, IDSS = 8, VP = −4` | `IDQ = 2.000 mA`, `VGSQ = −2.000 V`, `VDSQ = 9.000 V`, `VALID (Saturation)` |
| AC-05 | เหมือน AC-04 แต่ `VDD = 6` | ตัวเลขเหมือน AC-04 แต่ `VDSQ = 0.000 V` และ **WARNING: ไม่ผ่าน Saturation** (ต้องมี `VDS ≥ 2.000 V`) |
| AC-06 | `VP = +4` | error ภาษาไทย "VP ต้องติดลบ" + exit code ≠ 0 (ไม่คำนวณต่อ) |
| AC-07 | `VGS = +1` | error "VGS > 0 อยู่นอกขอบเขตแบบจำลอง" + exit code ≠ 0 |
| AC-08 | รัน AC-04 | มีไฟล์ `outputs/transfer_curve.png`; แกนชื่อ+หน่วย (`VGS (V)`, `ID (mA)`); มีจุด Q; และ stdout พิมพ์พิกัด Q (`VGS = -2.000 V`, `ID = 2.000 mA`) เป็นหลักฐานที่ตรวจด้วยเครื่องได้ |
| AC-09 | `VDD = 15, RD = 2, RS = 0, IDSS = 8, VP = −4` | `VGSQ = 0.000 V`, `IDQ = 8.000 mA`, `VDSQ = −1.000 V` และ **WARNING: VDS ติดลบ — จุดทำงานนี้เป็นไปไม่ได้ทางฟิสิกส์** (ไม่หารด้วยศูนย์, โปรแกรมไม่ crash) |

## 5) Out-of-Scope

- AC small-signal (gm, rd, gain), Fixed-Bias / Voltage-Divider Bias, P-channel JFET, MOSFET
- Web (Flask), GUI, SPICE, ฐานข้อมูล, การรับค่าจากไฟล์
- Temperature effect, device tolerance, non-ideal (Channel-Length Modulation)

## 6) Input / Output Contract

**ระบบหน่วยที่เลือก: mA + kΩ + V** (คูณกันได้แรงดันเป็น V โดยตรง)
**กติกาการตั้งชื่อ:** ตัวแปรที่มีหน่วยต้องมี suffix เสมอ เช่น `idss_ma`, `vp_v`, `rd_kohm`, `id_ma`, `vds_v` — ห้ามใช้ค่าคนละหน่วยคูณกันโดยไม่แปลง

### 6.1 Input

| พารามิเตอร์ | flag | หน่วย | ขอบเขตที่ยอมรับ | พฤติกรรมเมื่อผิด |
|---|---|---|---|---|
| `IDSS` | `--idss` | mA | `> 0` | error |
| `VP` | `--vp` | V | `< 0` | error (VP ≥ 0 อยู่นอกแบบจำลอง N-channel) |
| `VDD` | `--vdd` | V | `> 0` | error |
| `RD` | `--rd` | kΩ | `≥ 0` | error |
| `RS` | `--rs` | kΩ | `≥ 0` | error |
| `VGS` | `--vgs` | V | `≤ 0` (และใช้ได้เฉพาะช่วง) | `VGS ≤ VP` → CUTOFF; `VGS > 0` → error |

> ใน PowerShell ให้เขียน `--vp=-4` (มี `=`) เพื่อกันการตีความเป็น flag

### 6.2 Output

| ผลลัพธ์ | หน่วย | รูปแบบ |
|---|---|---|
| `ID` (transfer) | mA | 3 ตำแหน่ง |
| `IDQ`, `VGSQ`, `VDSQ` | mA, V, V | 3 ตำแหน่ง |
| Operating region | — | `VALID (Saturation)` / `CUTOFF` / `WARNING` |
| ตาราง `VGS → ID` | V, mA | ช่วงละ 0.5 V (บังคับให้มีจุดปลาย `VP` และ `0` เสมอ) |
| จุดที่ตรวจ (เมื่อมี `--vgs`) | V, mA | `VGS`, `ID` + สถานะ `OK` / `CUTOFF` |
| กราฟ | — | `outputs/transfer_curve.png` |

### 6.3 กรณีที่โปรแกรมต้องไม่ให้คำตอบแบบ "สำเร็จ"
1. `VP ≥ 0`, `IDSS ≤ 0`, `VDD ≤ 0`, `RD < 0`, `RS < 0`, ค่าที่ไม่ใช่ตัวเลข → error + exit ≠ 0
2. `VGS > 0` → error (นอกขอบเขตแบบจำลอง)
3. แก้สมการ Self-Bias แล้วได้ `IDQ ≤ 1e-6 × IDSS` (กระแสใกล้ศูนย์) → รายงาน **CUTOFF: IDQ ≈ 0** ไม่เรียกว่า Q-point ที่ใช้ได้
4. `VDS < VGS − VP` → แสดงตัวเลข + **WARNING** ตาม Q2 (ไม่เรียกว่า Q-point ที่ใช้ได้)

## 7) Architecture / Data Flow

```mermaid
flowchart TD
    IN["CLI arguments<br/>idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm, vgs_v?"] --> VAL["validate.py<br/>parse + range check"]
    VAL -->|"invalid"| ERR["Thai error message<br/>exit code 2"]
    VAL -->|"valid"| TM["jfet_model.py<br/>transfer_current()<br/>transfer_curve()"]
    VAL --> SB["self_bias.py<br/>solve_self_bias()"]
    TM --> OUT["cli.py<br/>print table + Q-point"]
    SB --> REG["region check<br/>VDS >= VGS - VP"]
    REG --> OUT
    TM --> PLOT["cli.py<br/>save outputs/transfer_curve.png"]
    OUT --> USER["Console: numbers + VALID/WARNING"]
    PLOT --> FILE["PNG evidence"]
```

### 7.1 หน้าที่ของแต่ละโมดูล

| โมดูล / ฟังก์ชัน | รับอะไร | ทำอะไร | คืนอะไร |
|---|---|---|---|
| `src/validate.py` → `parse_inputs(argv)` | `argv` | แปลงเป็น float, ตรวจช่วงตาม §6.1 | `Params` (มีหน่วยในชื่อ) หรือ raise `InputError(msg)` |
| `src/jfet_model.py` → `transfer_current(idss_ma, vp_v, vgs_v)` | 3 ค่า | Shockley / Cutoff / ปฏิเสธ `VGS > 0` | `id_ma` (float) หรือ raise |
| `src/jfet_model.py` → `transfer_curve(idss_ma, vp_v, step_v=0.1)` | 2 ค่า + step | วน `VGS` จาก `VP` ถึง `0` (จำนวนช่วงจำกัด 40–2000) | `list[tuple[float, float]]` |
| `src/jfet_model.py` → `table_rows(idss_ma, vp_v, step_v=0.5, extra_vgs=None)` | 2 ค่า + step | เลือกแถวทุก 0.5 V, เติมจุดปลาย `VP`/`0` และแถว `extra_vgs` | `list[tuple[float, float]]` |
| `src/self_bias.py` → `solve_self_bias(idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm)` | 5 ค่า | bisection หา `IDQ` ใน `[0, min(IDSS, \|VP\|/RS)]`, คำนวณ `VGSQ/VDSQ`, ตัดสิน region | `BiasResult(idq_ma, vgsq_v, vdsq_v, region, messages)` |
| `src/plot.py` → `save_plot(curve, result, vgs_marker_v, outdir="outputs")` | curve + ผล + VGS (ถ้ามี) | วาดกราฟ (backend Agg) พร้อมจุด Q | path ของ PNG |
| `src/cli.py` → `main()` | `argv` | เรียกทุกส่วน, พิมพ์ตาราง/Q-point/จุดที่ตรวจ, บันทึก PNG, จัดการ error/exit code | exit code |

### 7.2 ลำดับการทำงาน
1. parse + validate → 2. `transfer_curve` → 3. `solve_self_bias` → 4. `transfer_current` ที่ `--vgs` (ถ้ามี) → 5. พิมพ์ตาราง/Q-point/สถานะ/จุดที่ตรวจ → 6. บันทึก PNG

### 7.3 กติกาการตัดสิน Region (สอดคล้อง Q2)
```
ถ้า IDQ <= 1e-6 * IDSS            -> region = "CUTOFF"  + ข้อความ "IDQ ≈ 0"
ถ้า VDSQ >= VGSQ - VP และ VDSQ >= 0 -> region = "VALID (Saturation)"
ถ้า VDSQ < 0                        -> region = "WARNING" + ข้อความ "VDS ติดลบ — จุดทำงานเป็นไปไม่ได้ทางฟิสิกส์"
ถ้า VDSQ < VGSQ - VP                -> region = "WARNING" + พิมพ์ตัวเลขครบ + บอกค่าที่ต้องมี
```

> หมายเหตุ: เงื่อนไข WARNING ทั้งสองข้ออาจเกิดพร้อมกันได้ (เช่น `RS = 0`) — โปรแกรมพิมพ์ทุกข้อความที่เกี่ยวข้อง

### 7.4 Implementation notes (การตัดสินของผู้สร้าง — ไม่เปลี่ยนขอบเขต)

1. **argparse กับเลขติดลบ:** รองรับทั้ง `--vp -4` และ `--vp=-4`; แปลง error ของ argparse เป็นข้อความไทย + exit 2
2. **กริดกราฟ:** สร้างจาก `VP` ถึง `0` ด้วย step 0.1 V แต่จำกัดจำนวนช่วงไว้ที่ 40–2000 ช่วง เพื่อไม่ให้ `|VP|` ใหญ่มากแล้วสร้างจุดจนหน่วยความจำหมด; บังคับให้มีจุด `VP` และ `0` เสมอ (กัน float drift); ตารางพิมพ์ทุก 0.5 V, เติมจุดปลาย และเพิ่มแถวของ `--vgs` ถ้าอยู่นอกกริด
3. **Cutoff:** ใช้ epsilon สัมพัทธ์ `1e-6 × IDSS` ในการตัดสิน "ID ≈ 0" — ไม่ตัดสินจากค่าที่ปัดแล้ว
4. **จุด Q บนกราฟ:** พล็อตจากผล self-bias เสมอ (ไม่ต้องมี `--vgs`); ถ้ามี `--vgs` เพิ่ม marker ที่สอง
5. **matplotlib บน Windows:** เรียก `matplotlib.use("Agg")` ก่อน import pyplot, `os.makedirs("outputs", exist_ok=True)`, `savefig` แล้ว `close`; ตั้ง stdout เป็น UTF-8 กันข้อความไทยเพี้ยน
6. **exit code:** error = 2, WARNING/CUTOFF = 0 (มีผลลัพธ์แต่ไม่ผ่านเงื่อนไข), ปกติ = 0
7. **Solver:** ใช้ **bisection** บนช่วง `ID ∈ [0, min(IDSS, |VP|/RS)]` (เทียบเท่า `VGS ∈ [VP, 0]`) แทนสูตรกำลังสอง — ได้รากทางฟิสิกส์เสมอ ไม่มี catastrophic cancellation เมื่อ `RS` หรือ `VP` เล็กมาก และไม่ต้องพิมพ์รากที่ถูกปฏิเสธ
8. **การแสดงเลขศูนย์:** `_fmt3()` แปลงค่า `|x| < 5e-4` เป็น `"0.000"` เพื่อไม่ให้เกิด `-0.000` ทั้งในผลลัพธ์และข้อความเตือน

## 8) โครงสร้างไฟล์

```
jfet-analyzer/
├── src/
│   ├── __init__.py
│   ├── validate.py
│   ├── jfet_model.py
│   ├── self_bias.py
│   ├── plot.py
│   └── cli.py
├── tests/            (unittest: validate, jfet_model, self_bias, plot, cli)
├── scripts/run_cases.ps1
├── docs/ (ideas.md, design.md, validation.md, run_output.txt)
└── outputs/transfer_curve.png
```

คำสั่งรัน: `python -m src.cli --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 [--vgs=-2]`

## 9) Decision Log (Step 2)

| # | ประเด็น | ทางเลือก | ตัดสินใจ | เหตุผล |
|---|---|---|---|---|
| Q1 | ระบุ `VGS` อย่างไร | A: flag ไม่บังคับ / B: auto จุดสำคัญ / C: 2 subcommand | **A** | ตรวจ J1–J3 ด้วยคำสั่งจริง, entry point เดียว |
| Q2 | ตอนไม่ผ่าน Saturation | A: พิมพ์ตัวเลข+ป้าย / B: ปฏิเสธ / C: พิมพ์เฉพาะหลักฐาน | **A** | เทียบ Expected/Observed ได้ และไม่ใช่ false success |
| Q3 | ผลลัพธ์/กราฟ | A: บันทึก PNG + ตาราง / B: show() / C: ไฟล์เท่านั้น | **A** | ได้หลักฐานใน repo + ตัวเลขสำหรับ validation.md |

## 10) การอนุมัติ Design

- [x] **Design reviewed and approved by me** (อนุมัติใน Step 2, 15 ธ.ค. 2569)
- **เหตุผลที่เลือกโครงสร้างนี้:** แยกส่วน validate / transfer / self-bias ตามลำดับการสอน ทำให้รันทดสอบได้ทีละส่วน และเปลี่ยนเฉพาะจุดที่ผิดได้โดยไม่กระทบส่วนอื่น
