"""项目3 结论图：13 区 × 9 年 NDVI 矩阵 + 2016→2023 变化幅度。

只读 out/district_year.csv，不碰原始影像。
用法：python src/04_plot_summary.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "out"

# 2024 年武昌/洪山/新洲覆盖率 78.7%/83.3%/90.4%，该年不可与其他年直接比较
UNRELIABLE_YEAR = 2024


def main():
    df = pd.read_csv(OUT / "district_year.csv", encoding="utf-8-sig")

    mat = df.pivot(index="district", columns="year", values="ndvi_mean")
    area = df.groupby("district")["area_km2"].mean()
    mat = mat.loc[area.sort_values(ascending=False).index]      # 大区在上

    end_year = UNRELIABLE_YEAR - 1
    delta = (mat[end_year] - mat[2016]).sort_values()

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.5, 7.2), dpi=150,
        gridspec_kw={"width_ratios": [1.55, 1], "wspace": 0.32},
    )

    # ---------- 左：13 区 × 9 年矩阵 ----------
    im = ax1.imshow(mat.values, cmap="RdYlGn", vmin=0.05, vmax=0.65, aspect="auto")
    ax1.set_xticks(range(len(mat.columns)))
    ax1.set_xticklabels(
        [str(c) + ("*" if c == UNRELIABLE_YEAR else "") for c in mat.columns],
        fontsize=9,
    )
    ax1.set_yticks(range(len(mat.index)))
    ax1.set_yticklabels(
        [f"{n}  {area[n]:.0f} km²" for n in mat.index], fontsize=9
    )
    ax1.set_title("区均 NDVI（200 m 网格，区内有效像元算术平均）", fontsize=11, pad=10)

    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat.values[i, j]
            ax1.text(
                j, i, f"{v:.3f}", ha="center", va="center", fontsize=7.2,
                color="white" if (v < 0.25 or v > 0.58) else "black",
            )

    # 2024 列加框，标明低覆盖
    j24 = list(mat.columns).index(UNRELIABLE_YEAR)
    ax1.add_patch(
        Rectangle(
            (j24 - 0.5, -0.5), 1, mat.shape[0],
            fill=False, edgecolor="#7b2d8e", linewidth=2.4, linestyle=(0, (4, 2)),
        )
    )
    cb = fig.colorbar(im, ax=ax1, fraction=0.032, pad=0.015)
    cb.set_label("NDVI", fontsize=9)

    # ---------- 右：2016 → 2023 变化 ----------
    colors = ["#2166ac" if v > 0 else "#b2182b" for v in delta.values]
    ax2.barh(range(len(delta)), delta.values, color=colors, height=0.68)
    ax2.set_yticks(range(len(delta)))
    ax2.set_yticklabels(delta.index, fontsize=9)
    ax2.axvline(0, color="black", linewidth=0.9)
    ax2.set_xlabel("ΔNDVI（2023 − 2016）；灰带 ±0.02 内不解释", fontsize=9.5)
    ax2.set_title("九年变化幅度（仅用可比年份）", fontsize=11, pad=10)
    ax2.grid(axis="x", alpha=0.25, linestyle=":")
    ax2.set_axisbelow(True)

    for i, v in enumerate(delta.values):
        ax2.text(
            v + (0.0025 if v > 0 else -0.0025), i, f"{v:+.3f}",
            va="center", ha="left" if v > 0 else "right", fontsize=7.6,
        )
    ax2.set_xlim(delta.min() - 0.022, delta.max() + 0.030)

    # 噪声带：±0.02 以内不解释
    ax2.axvspan(-0.02, 0.02, color="gray", alpha=0.13, zorder=0)

    fig.suptitle(
        "武汉市 13 区植被绿度 2016–2024｜中心城区显著变绿，全市无单调趋势",
        fontsize=13.5, y=0.985,
    )
    fig.text(
        0.5, 0.005,
        "数据：Sentinel-2 L2A（Planetary Computer），200 m 网格，SCL 去云，年度中值合成。"
        "* 2024 年武昌/洪山/新洲覆盖率仅 78.7%/83.3%/90.4%，该年数据不参与变化幅度计算。",
        ha="center", fontsize=7.6, color="#666666",
    )

    png = OUT / "summary_2016_2024.png"
    fig.savefig(png, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("写出", png)

    print("\n城市四区变化：")
    for n in ("江汉区", "硚口区", "汉阳区", "江岸区"):
        print(f"  {n}  {mat.loc[n, 2016]:.3f} → {mat.loc[n, end_year]:.3f}"
              f"  ({mat.loc[n, end_year] - mat.loc[n, 2016]:+.3f})")


if __name__ == "__main__":
    main()
