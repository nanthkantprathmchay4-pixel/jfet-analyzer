"""แบบจำลอง Transfer Characteristic ของ N-channel JFET (Shockley, DC)

ID = IDSS * (1 - VGS/VP)^2  ใช้ได้เฉพาะช่วง VP <= VGS <= 0 (VP < 0)
"""

from __future__ import annotations


def transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """กระแส Drain (mA) ที่ VGS ที่กำหนด

    VGS <= VP -> Cutoff (0 mA); VGS > 0 -> นอกขอบเขตแบบจำลอง (ValueError)
    """
    if vgs_v > 0:
        raise ValueError("VGS > 0 อยู่นอกขอบเขตแบบจำลอง")
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def transfer_curve(idss_ma: float, vp_v: float, step_v: float = 0.1) -> list[tuple[float, float]]:
    """ชุดข้อมูล (VGS, ID) จาก VP ถึง 0 V — มีจุดปลายทั้งสองเสมอ

    จำนวนช่วงถูกจำกัดที่ 40..2000 เพื่อกันหน่วยความจำหมดเมื่อ |VP| ใหญ่มาก
    และยังได้เส้นโค้งเรียบพอเมื่อ |VP| เล็กมาก
    """
    if step_v <= 0:
        raise ValueError("step_v ต้องมากกว่า 0")
    segments = min(2000, max(40, int(round(abs(vp_v) / step_v))))
    points: list[tuple[float, float]] = []
    for index in range(segments + 1):
        vgs_v = vp_v * (1.0 - index / segments)  # ลดการสะสม float drift
        points.append((vgs_v, transfer_current(idss_ma, vp_v, vgs_v)))
    points[0] = (vp_v, 0.0)
    points[-1] = (0.0, idss_ma)
    return points


def table_rows(
    idss_ma: float,
    vp_v: float,
    step_v: float = 0.5,
    extra_vgs: float | None = None,
) -> list[tuple[float, float]]:
    """แถวตาราง VGS -> ID ทุก step_v โวลต์ และเพิ่มแถว extra_vgs ถ้าระบุ"""
    if step_v <= 0:
        raise ValueError("step_v ต้องมากกว่า 0")
    rows = [
        (vgs_v, id_ma)
        for vgs_v, id_ma in transfer_curve(idss_ma, vp_v)
        if abs(vgs_v / step_v - round(vgs_v / step_v)) < 1e-9
    ]
    # ต้องเห็นจุดปลายทั้งสองของช่วงเสมอ แม้ VP จะไม่อยู่บนกริด step_v
    for endpoint in (vp_v, 0.0):
        if not any(abs(endpoint - vgs) < 1e-9 for vgs, _ in rows):
            rows.append((endpoint, transfer_current(idss_ma, vp_v, endpoint)))
    if extra_vgs is not None and not any(abs(extra_vgs - vgs) < 1e-9 for vgs, _ in rows):
        rows.append((extra_vgs, transfer_current(idss_ma, vp_v, extra_vgs)))
    rows.sort(key=lambda row: row[0])
    return rows
