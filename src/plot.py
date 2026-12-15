"""บันทึกกราฟ Transfer Curve พร้อมจุด Q (headless ด้วย backend Agg)"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402  (ต้องตั้ง backend ก่อน)

from .jfet_model import transfer_current  # noqa: E402
from .self_bias import BiasResult  # noqa: E402


def save_plot(
    curve: list[tuple[float, float]],
    result: BiasResult,
    vgs_marker_v: float | None,
    outdir: str = "outputs",
    filename: str = "transfer_curve.png",
) -> str:
    """วาดกราฟ ID vs VGS แล้วบันทึกเป็น PNG คืน path ของไฟล์"""
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, filename)

    figure, axes = plt.subplots(figsize=(7.2, 4.6), dpi=120)
    vgs_values = [vgs_v for vgs_v, _ in curve]
    id_values = [id_ma for _, id_ma in curve]

    axes.plot(vgs_values, id_values, color="#07766e", linewidth=2.4,
              label="Transfer Curve (Shockley)")
    axes.plot([result.vgsq_v], [result.idq_ma], marker="o", markersize=9,
              color="#a65a2c", linestyle="none",
              label=f"Q: VGSQ={result.vgsq_v:.3f} V, IDQ={result.idq_ma:.3f} mA")
    axes.annotate(
        "Q",
        (result.vgsq_v, result.idq_ma),
        textcoords="offset points",
        xytext=(9, 8),
        fontweight="bold",
        fontsize=13,
        color="#815025",
    )

    if vgs_marker_v is not None:
        id_at_marker = transfer_current(
            idss_ma=id_values[-1], vp_v=vgs_values[0], vgs_v=vgs_marker_v
        )
        axes.plot([vgs_marker_v], [id_at_marker], marker="s", markersize=7,
                  color="#125e8d", linestyle="none",
                  label=f"VGS={vgs_marker_v:.3f} V, ID={id_at_marker:.3f} mA")

    axes.set_xlabel("VGS (V)")
    axes.set_ylabel("ID (mA)")
    axes.set_title("N-channel JFET Transfer Characteristic (Shockley)")
    axes.grid(True, alpha=0.3)
    axes.legend(loc="upper left", fontsize=9)
    figure.tight_layout()
    figure.savefig(path, bbox_inches="tight")
    plt.close(figure)
    return path
