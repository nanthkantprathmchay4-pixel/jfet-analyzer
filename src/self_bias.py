"""หาจุดทำงาน (Q-point) ของวงจร N-channel JFET DC Self-Bias และตรวจย่านการทำงาน

VGS = -ID*RS,  ID = IDSS*(1 - VGS/VP)^2  →  สมการกำลังสองในตัวแปร ID
ต้องเลือกรากที่อยู่ในช่วงทางฟิสิกส์ VP <= VGS <= 0 เท่านั้น
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

REGION_VALID = "VALID (Saturation)"
REGION_WARNING = "WARNING"
REGION_CUTOFF = "CUTOFF"

_TOL = 1e-9


@dataclass(frozen=True)
class BiasResult:
    """ผลการแก้สมการ Self-Bias พร้อมสถานะและคำอธิบาย"""

    idq_ma: float
    vgsq_v: float
    vdsq_v: float
    region: str
    messages: list[str] = field(default_factory=list)
    roots_ma: list[float] = field(default_factory=list)


def solve_self_bias(
    idss_ma: float,
    vp_v: float,
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
) -> BiasResult:
    """แก้สมการ Self-Bias แล้วคืน Q-point + ย่านการทำงาน

    หน่วย: mA, V, kΩ (mA × kΩ = V)
    """
    roots_ma = _solve_roots(idss_ma, vp_v, rs_kohm)
    physical = [x for x in roots_ma if -x * rs_kohm >= vp_v - _TOL and -x * rs_kohm <= _TOL]

    messages: list[str] = []
    if not physical:
        # defensive: ตามการวิเคราะห์ วงจร Self-Bias (RS > 0) มีรากในช่วงนี้เสมอ
        messages.append(
            "ไม่พบรากที่อยู่ในช่วง VP <= VGS <= 0 — วงจรอยู่ในย่าน Cutoff ตามแบบจำลองนี้"
        )
        return BiasResult(0.0, 0.0, vdd_v, REGION_CUTOFF, messages, roots_ma)

    idq_ma = physical[0]
    vgsq_v = -idq_ma * rs_kohm
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)

    if vdsq_v < 0:
        messages.append(
            f"VDS ติดลบ ({vdsq_v:.3f} V) — จุดทำงานนี้เป็นไปไม่ได้ทางฟิสิกส์"
        )

    vds_required_v = vgsq_v - vp_v
    if vdsq_v < vds_required_v:
        messages.append(
            f"ไม่ผ่านเงื่อนไข Saturation: ต้องมี VDS >= {vds_required_v:.3f} V "
            f"แต่ได้ VDS = {vdsq_v:.3f} V (แบบจำลอง Shockley ไม่ครอบคลุมกรณีนี้)"
        )

    region = REGION_WARNING if messages else REGION_VALID
    return BiasResult(idq_ma, vgsq_v, vdsq_v, region, messages, roots_ma)


def _solve_roots(idss_ma: float, vp_v: float, rs_kohm: float) -> list[float]:
    """รากของสมการกำลังสอง (mA) เรียงจากน้อยไปมาก"""
    if rs_kohm == 0:
        return [idss_ma]

    a = idss_ma * rs_kohm**2 / vp_v**2
    b = 2.0 * idss_ma * rs_kohm / vp_v - 1.0
    c = idss_ma

    discriminant = b * b - 4.0 * a * c
    if discriminant < 0:
        return []
    root = math.sqrt(discriminant)
    return sorted([(-b + root) / (2.0 * a), (-b - root) / (2.0 * a)])
