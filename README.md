# jfet-analyzer

เครื่องมือ CLI สำหรับวิเคราะห์ **N-channel JFET** แบบ DC: สร้าง Transfer Characteristic ตามแบบจำลอง Shockley, หาจุดทำงาน **Self-Bias** (Q-point), ตรวจย่านการทำงาน และบันทึกกราฟ

เขียนด้วย Python ล้วน (standard library + matplotlib) — ไม่มีเว็บ ไม่มี GUI ไม่มี SPICE

## กราฟ Transfer Characteristic

![N-channel JFET Transfer Characteristic (Shockley) พร้อมจุด Q](outputs/transfer_curve.png)

กราฟตัวอย่าง: `IDSS = 8 mA`, `VP = −4 V` — จุด **Q** คือจุดทำงาน Self-Bias (`VGSQ = −2.000 V`, `IDQ = 2.000 mA`) จากวงจร `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ` (ไฟล์รูปที่โปรแกรมบันทึกไว้ที่ `outputs/transfer_curve.png`)

## Requirements

- Python 3.15 (ทดสอบกับ 3.15.2)
- matplotlib (`requirements.txt`)

## การติดตั้ง

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## วิธีรัน

```powershell
# Q-point + ตาราง + กราฟ
python -m src.cli --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1

# ตรวจค่า ID ที่ VGS ที่ต้องการเพิ่มด้วย (ไม่บังคับ)
python -m src.cli --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-2
```

> หน่วย: `--idss` mA · `--vp` V (ต้องติดลบ) · `--vdd` V · `--rd`, `--rs` kΩ · `--vgs` V
> ใน PowerShell ให้เขียน `--vp=-4` (มี `=`) เพื่อกันการตีความเป็น flag

รันชุดทดสอบ: `python -m unittest discover -s tests -v` (40 tests)

## ตัวอย่าง Input

```text
python -m src.cli --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --vgs=-2
```

## ตัวอย่าง Output (ย่อ)

```text
--- Transfer Characteristic (Shockley) ---
  VGS (V)      ID (mA)
    -4.00        0.000
    -2.00        2.000
    -0.50        6.125
     0.00        8.000

--- Q-point (Self-Bias) ---
  IDQ  = 2.000 mA
  VGSQ = -2.000 V
  VDSQ = 9.000 V

STATUS: VALID (Saturation)

--- จุดที่ตรวจ (VGS) ---
  VGS   = -2.000 V
  ID    = 2.000 mA
  สถานะ: OK (อยู่ในช่วง VP ≤ VGS ≤ 0)

บันทึกกราฟ: outputs\transfer_curve.png
```

กรณีที่แบบจำลองใช้ไม่ได้ (เช่น `--vdd 6`) โปรแกรมยังพิมพ์ตัวเลขให้เทียบ แต่ติดป้าย `STATUS: WARNING` พร้อมเหตุผล และ **exit code 0** (มีผลลัพธ์แต่ไม่ผ่านเงื่อนไข)

## โครงสร้างไฟล์

```text
jfet-analyzer/
├── src/
│   ├── validate.py     # รับ/ตรวจพารามิเตอร์ (argparse + ช่วงค่า)
│   ├── jfet_model.py   # Shockley: transfer_current, transfer_curve, table_rows
│   ├── self_bias.py    # solve_self_bias: bisection + ตัดสิน region
│   ├── plot.py         # save_plot: กราฟ PNG (backend Agg)
│   └── cli.py          # main: ประกอบทุกส่วน + exit code
├── tests/              # unittest 40 tests
├── docs/
│   ├── ideas.md        # แนวคิดก่อนใช้ AI + AI review
│   ├── design.md       # requirements, contract, architecture
│   ├── validation.md   # 9 เคสพร้อม Expected/Observed/PASS-FAIL
│   └── run_output.txt  # stdout/stderr จริงของทุกเคส
├── scripts/run_cases.ps1
└── outputs/transfer_curve.png
```

## ข้อจำกัดของแบบจำลอง

- วิเคราะห์ **DC** เท่านั้น (ไม่มี AC small-signal, ไม่มี gm/rd/gain)
- ใช้ **สมการ Shockley** ซึ่งใช้ได้เฉพาะช่วง `VP ≤ VGS ≤ 0`; `VGS ≤ VP` = Cutoff
- ต้องผ่านเงื่อนไข Saturation `VDS ≥ VGS − VP` มิฉะนั้นโปรแกรมจะรายงาน WARNING แทน Q-point ที่ใช้ได้
- ถ้ากระแสที่แก้ได้ใกล้ศูนย์ (`IDQ ≤ 1e-6 × IDSS`) โปรแกรมจะรายงาน `CUTOFF` แทน `VALID`
- สมมติฐานอุดมคติ: ไม่คิด temperature effect, device tolerance, channel-length modulation
- รองรับเฉพาะ N-channel JFET + Self-Bias (ไม่มี Fixed/Divider bias, P-channel, MOSFET)

## อ้างอิง

- ENG29 2121 Lab 05 — Individual JFET Project: Design, Build & Verify
- IIT Kharagpur Virtual Labs — N-channel JFET theory (Shockley model และ operating regions)
