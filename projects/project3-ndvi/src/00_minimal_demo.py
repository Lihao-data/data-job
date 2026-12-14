"""最小可运行样例：搜一景 -> 签名 -> 读窗口 -> 算 NDVI -> 出图。

这是梯子，不是交付物。跑通它之后，你要把它改造成能跑 9 年的东西。

运行：
    cd projects/project3-ndvi
    ../../.venv/Scripts/python.exe src/00_minimal_demo.py
"""
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"  # 别让 GDAL 去列远程目录，很慢

import numpy as np
import rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rasterio.transform import Affine
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
from my_tools import search
from my_tools import sign
from my_tools import read_window
from my_tools import my_ndvi
# 相对路径按脚本位置算，不按「当前工作目录」算。
# 否则在 PyCharm 里把 working directory 设成 src/，图会写进 src/out/，看着"跑成功了"其实存错地方。
BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "out"
#STAC获取有什么数据,在哪里
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
#数据临时通行证
SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="

# 窗口：汉口 + 武昌北部 + 长江。经纬度，WGS84。
# 注意这块框不是随便选的：单景 tile T50RKV 只覆盖 30.61°N 以北，
# 我把框压到 30.63–30.78 才让整块都落在这一景里。全市做不到——武汉跨 2 个 UTM 带、4 个 tile。
BBOX_LONLAT = (114.30, 30.63, 114.50, 30.78)
#设置全局字体,防止乱码或者不显示
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]


def main():
    t0 = time.time()
    print("[1] 检索 2020 年 8 月，云量 <10%")
    #获取需要的整个数据,即所有景,已经按照云量排好
    feats = search(BBOX_LONLAT, "2020-08-01", "2020-08-31")
    if not feats:
        raise SystemExit("没有可用影像，换个月份或放宽云量阈值")
    #取了第一个景
    it = feats[0]
    #properties为景的元数据,即描述类数据
    p = it["properties"]
    print(f"    选中 {it['id']}")
    print(f"    日期 {p['datetime'][:10]}  平台 {p['platform']}  整景云量 {p['eo:cloud_cover']:.2f}%")

    print("[2] 签名并读取 B04(红) / B08(近红外)")
    red, prof = read_window(it["assets"]["B04"]["href"], BBOX_LONLAT)
    nir, _ = read_window(it["assets"]["B08"]["href"], BBOX_LONLAT)

    print("[3] 算 NDVI")
    ndvi = my_ndvi(red,nir)




    print("[4] 出图")
    OUT.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 9), dpi=150)
    im = ax.imshow(ndvi, cmap="RdYlGn", vmin=-0.4, vmax=0.8)
    ax.set_title(
        f"武汉主城区 NDVI（汉口—武昌）\n{p['datetime'][:10]}  {p['platform']}  "
        f"合成自 10m 原始影像，分析用 20m  均值 {v.mean():.2f}",
        fontsize=10,
    )
    ax.set_xticks([])
    ax.set_yticks([])
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, label="NDVI")
    path = OUT / "ndvi_2020_demo.png"
    fig.savefig(path, bbox_inches="tight")
    print(f"    已保存 {path}（总耗时 {time.time() - t0:.1f}s）")


if __name__ == "__main__":
    main()
