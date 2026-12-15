"""หาจุดทำงาน (Q-point) ของวงจร N-channel JFET DC Self-Bias และตรวจย่านการทำงาน

VGS = -ID*RS,  ID = IDSS*(1 - VGS/VP)^2

แก้สมการด้วยวิธี bisection ในช่วง ID ∈ [0, IDSS]:
    residual(ID) = ID - IDSS*(1 + ID*RS/VP)^2
    residual(0) = -IDSS < 0  และ  residual(IDSS) >= 0  (เมื่อ VP < 0)
ช่วงค้นหาถูกจำกัดที่ ID ∈ [0, IDSS] ซึ่งเทียบเท่า VGS ∈ [VP, 0]
จึงได้รากทางฟิสิกส์เสมอ และไม่เกิด catastrophic cancellation
แบบสูตรกำลังสองเมื่อ RS เล็กหรือ VP เล็กมาก
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

REGION_VALID = "VALID (Saturation)"
REGION_WARNING = "WARNING"
REGION_CUTOFF = "CUTOFF"

# ถ้า IDQ ต่ำกว่าเศษส่วนนี้ของ IDSS ให้ถือว่าใกล้อิ่มตัวตัด (cutoff)
_CUTOFF_FRACTION = 1e-6
_BISECTION_ITERATIONS = 200


@dataclass(frozen=True)
class BiasResult:
    """ผลการแก้สมการ Self-Bias พร้อมสถานะและคำอธิบาย"""

    idq_ma: float
    vgsq_v: float
    vdsq_v: float
    region: str
    messages: list[str] = field(default_factory=list)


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
    idq_ma = _solve_id(idss_ma, vp_v, rs_kohm)
    vgsq_v = -idq_ma * rs_kohm
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)

    if not all(math.isfinite(v) for v in (idq_ma, vgsq_v, vdsq_v)):
        messages = ["ผลคำนวณไม่เป็นจำนวนจำกัด — ตรวจสอบขนาดของ IDSS, VP, RD, RS อีกครั้ง"]
        return BiasResult(idq_ma, vgsq_v, vdsq_v, REGION_WARNING, messages)

    if idq_ma <= _CUTOFF_FRACTION * idss_ma:
        return BiasResult(
            idq_ma,
            vgsq_v,
            vdsq_v,
            REGION_CUTOFF,
            [f"IDQ ≈ 0 ({idq_ma:.3e} mA) — วงจรอยู่ในย่าน Cutoff ตามแบบจำลองนี้"],
        )

    messages: list[str] = []
    if vdsq_v < -5e-4:
        messages.append(
            f"VDS ติดลบ ({_fmt(vdsq_v)} V) — จุดทำงานนี้เป็นไปไม่ได้ทางฟิสิกส์"
        )

    vds_required_v = vgsq_v - vp_v
    if vdsq_v < vds_required_v:
        messages.append(
            f"ไม่ผ่านเงื่อนไข Saturation: ต้องมี VDS >= {_fmt(vds_required_v)} V "
            f"แต่ได้ VDS = {_fmt(vdsq_v)} V (แบบจำลอง Shockley ไม่ครอบคลุมกรณีนี้)"
        )

    region = REGION_WARNING if messages else REGION_VALID
    return BiasResult(idq_ma, vgsq_v, vdsq_v, region, messages)


def _solve_id(idss_ma: float, vp_v: float, rs_kohm: float) -> float:
    """รากของสมการ Self-Bias (mA) จาก bisection

    ช่วงค้นหา [0, min(IDSS, |VP|/RS)] ซึ่งรับประกันว่า residual เปลี่ยนเครื่องหมาย
    เพราะที่ ID = |VP|/RS จะได้ VGS = VP (ID_shockley = 0) และที่ IDSS ได้ VGS = 0
    """
    if rs_kohm <= 0.0:
        return idss_ma

    upper = min(idss_ma, -vp_v / rs_kohm)
    if upper <= 0.0 or not math.isfinite(upper):
        upper = idss_ma

    low, high = 0.0, upper
    for _ in range(_BISECTION_ITERATIONS):
        mid = 0.5 * (low + high)
        ratio = 1.0 + mid * rs_kohm / vp_v
        residual = -math.inf if abs(ratio) > 1e150 else mid - idss_ma * ratio * ratio
        if residual < 0.0:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def _fmt(value: float) -> str:
    """ทศนิยม 3 ตำแหน่ง และไม่แสดง -0.000"""
    if abs(value) < 5e-4:
        return "0.000"
    return f"{value:.3f}"
