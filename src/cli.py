"""CLI: ประกอบทุกส่วนแล้วพิมพ์ผลลัพธ์ (Task 5 จะเติมการบันทึกกราฟ)"""

from __future__ import annotations

import sys
from typing import Sequence

from .jfet_model import table_rows, transfer_curve
from .plot import save_plot
from .self_bias import REGION_VALID, BiasResult, solve_self_bias
from .validate import InputError, parse_inputs


def _fmt3(value: float) -> str:
    """ทศนิยม 3 ตำแหน่ง และไม่แสดง -0.000"""
    if abs(value) < 5e-4:
        return "0.000"
    return f"{value:.3f}"


def format_table(rows: list[tuple[float, float]]) -> list[str]:
    """บรรทัดตาราง VGS -> ID"""
    lines = ["", "--- Transfer Characteristic (Shockley) ---", "  VGS (V)      ID (mA)"]
    lines += [f"  {vgs_v:7.2f}      {id_ma:7.3f}" for vgs_v, id_ma in rows]
    return lines


def format_result(result: BiasResult, vp_v: float, rs_kohm: float) -> list[str]:
    """บรรทัดสรุป Q-point, รากที่เลือก และสถานะ"""
    lines = [
        "",
        "--- Q-point (Self-Bias) ---",
        f"  IDQ  = {_fmt3(result.idq_ma)} mA",
        f"  VGSQ = {_fmt3(result.vgsq_v)} V",
        f"  VDSQ = {_fmt3(result.vdsq_v)} V",
    ]
    if result.roots_ma:
        lines += ["", "--- รากของสมการ (เลือกเฉพาะรากทางฟิสิกส์) ---"]
        for id_ma in result.roots_ma:
            vgs_v = -id_ma * rs_kohm
            in_range = vp_v - 1e-9 <= vgs_v <= 1e-9
            if in_range and abs(id_ma - result.idq_ma) < 1e-9:
                reason = f"ยอมรับ: VGS = {_fmt3(vgs_v)} V อยู่ในช่วง [{_fmt3(vp_v)}, 0]"
            elif not in_range:
                reason = f"ปฏิเสธ: VGS = {_fmt3(vgs_v)} V อยู่นอกช่วง [{_fmt3(vp_v)}, 0]"
            else:
                reason = "ปฏิเสธ: ไม่ใช่รากที่สอดคล้องกับ IDQ"
            lines.append(f"  ID = {_fmt3(id_ma)} mA   ({reason})")
    lines += ["", f"STATUS: {result.region}"]
    lines += [f"WARNING: {message}" for message in result.messages]
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    """คืน exit code: 0 = ปกติ/มี warning, 2 = input ผิด"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        params = parse_inputs(sys.argv[1:] if argv is None else argv)
    except InputError as exc:
        print(f"ข้อผิดพลาด: {exc}", file=sys.stderr)
        return 2

    curve = transfer_curve(params.idss_ma, params.vp_v)
    result = solve_self_bias(
        params.idss_ma, params.vp_v, params.vdd_v, params.rd_kohm, params.rs_kohm
    )

    rows = table_rows(params.idss_ma, params.vp_v, extra_vgs=params.vgs_v)
    for line in format_table(rows) + format_result(result, params.vp_v, params.rs_kohm):
        print(line)

    plot_path = save_plot(curve, result, params.vgs_v)
    print(f"\nบันทึกกราฟ: {plot_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
