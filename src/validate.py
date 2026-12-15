"""รับและตรวจสอบพารามิเตอร์ของ N-channel JFET จาก command line.

ระบบหน่วย: mA + kΩ + V (mA × kΩ = V)
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Sequence


class InputError(ValueError):
    """ค่าอินพุตไม่ถูกต้อง — ผู้เรียกต้องแปลงเป็นข้อความไทย + exit code 2"""


@dataclass(frozen=True)
class Params:
    """พารามิเตอร์ที่ตรวจแล้ว หน่วยฝังอยู่ในชื่อฟิลด์"""

    idss_ma: float
    vp_v: float
    vdd_v: float
    rd_kohm: float
    rs_kohm: float
    vgs_v: float | None = None


class _ThaiArgumentParser(argparse.ArgumentParser):
    """แปลง error ของ argparse เป็น InputError ภาษาไทย (ไม่ให้หลุด traceback)"""

    def error(self, message: str) -> None:  # type: ignore[override]
        if "required" in message:
            detail = message.split(":", 1)[-1].strip()
            raise InputError(f"ต้องระบุพารามิเตอร์ให้ครบ ขาด: {detail}")
        if "invalid float value" in message:
            detail = message.split(":", 1)[-1].strip()
            raise InputError(f"ค่าต้องเป็นตัวเลข: {detail}")
        raise InputError(f"พารามิเตอร์ไม่ถูกต้อง: {message}")


def _build_parser() -> argparse.ArgumentParser:
    parser = _ThaiArgumentParser(
        prog="jfet-analyzer",
        description="คำนวณ Transfer Curve และ Q-point ของ N-channel JFET Self-Bias",
    )
    parser.add_argument("--idss", required=True, type=float, help="IDSS (mA), > 0")
    parser.add_argument("--vp", required=True, type=float, help="VP = VGS(off) (V), < 0")
    parser.add_argument("--vdd", required=True, type=float, help="VDD (V), > 0")
    parser.add_argument("--rd", required=True, type=float, help="RD (kΩ), >= 0")
    parser.add_argument("--rs", required=True, type=float, help="RS (kΩ), >= 0")
    parser.add_argument("--vgs", type=float, default=None, help="VGS ที่ต้องการตรวจ (V), ไม่บังคับ")
    return parser


def parse_inputs(argv: Sequence[str]) -> Params:
    """แปลง argv เป็น Params ที่ตรวจช่วงค่าแล้ว"""
    args = _build_parser().parse_args(list(argv))
    params = Params(
        idss_ma=args.idss,
        vp_v=args.vp,
        vdd_v=args.vdd,
        rd_kohm=args.rd,
        rs_kohm=args.rs,
        vgs_v=args.vgs,
    )
    _validate_ranges(params)
    return params


def _validate_ranges(params: Params) -> None:
    numeric = {
        "IDSS": params.idss_ma,
        "VP": params.vp_v,
        "VDD": params.vdd_v,
        "RD": params.rd_kohm,
        "RS": params.rs_kohm,
    }
    if params.vgs_v is not None:
        numeric["VGS"] = params.vgs_v

    for name, value in numeric.items():
        if not math.isfinite(value):
            raise InputError(f"{name} ต้องเป็นจำนวนจริงจำกัด (ไม่ใช่ inf หรือ nan)")

    if params.idss_ma <= 0:
        raise InputError("IDSS ต้องมากกว่า 0 mA")
    if params.vp_v >= 0:
        raise InputError("VP ต้องติดลบ (N-channel JFET)")
    if params.vdd_v <= 0:
        raise InputError("VDD ต้องมากกว่า 0 V")
    if params.rd_kohm < 0:
        raise InputError("RD ต้องไม่ติดลบ")
    if params.rs_kohm < 0:
        raise InputError("RS ต้องไม่ติดลบ")
    if params.vgs_v is not None and params.vgs_v > 0:
        raise InputError("VGS > 0 อยู่นอกขอบเขตแบบจำลอง")
