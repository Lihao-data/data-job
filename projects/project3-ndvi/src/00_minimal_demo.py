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

# 相对路径按脚本位置算，不按「当前工作目录」算。
# 否则在 PyCharm 里把 working directory 设成 src/，图会写进 src/out/，看着"跑成功了"其实存错地方。
BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "out"

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="

# 窗口：汉口 + 武昌北部 + 长江。经纬度，WGS84。
# 注意这块框不是随便选的：单景 tile T50RKV 只覆盖 30.61°N 以北，
# 我把框压到 30.63–30.78 才让整块都落在这一景里。全市做不到——武汉跨 2 个 UTM 带、4 个 tile。
BBOX_LONLAT = (114.30, 30.63, 114.50, 30.78)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]


def search(bbox, start, end, cloud_lt=10, limit=20):
    """STAC 检索。返回 features 列表，按云量升序。"""
    body = {
        "collections": ["sentinel-2-l2a"],
        "bbox": list(bbox),
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": cloud_lt}},
        "limit": limit,
    }
    req = urllib.request.Request(
        STAC, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return sorted(data["features"], key=lambda f: f["properties"]["eo:cloud_cover"])


def sign(href):
    """原始 href -> 带 SAS token 的临时地址（约 1 小时过期）。"""
    with urllib.request.urlopen(SIGN + urllib.parse.quote(href, safe=""), timeout=60) as r:
        return json.loads(r.read())["href"]


def read_window(href, bbox_lonlat, down=2):
    """读任意 UTM 栅格里、经纬度框对应的那一块。返回 (数组, profile)。

    down=2 表示读出 20m（原图 10m 的一半）。这不是偷懒：
    COG 自带金字塔（overview），要 20m 时 GDAL 只传 1/4 的数据，
    实测同一块窗口 10m 要 60s、20m 要 12s。全量跑 9 年，这个差别是 3 小时 vs 40 分钟。
    """
    with rasterio.open(sign(href)) as src:
        # 关键：经纬度框必须先转成影像自己的投影坐标系，再算窗口
        utm = transform_bounds("EPSG:4326", src.crs, *bbox_lonlat)
        win = from_bounds(*utm, src.transform).round_offsets().round_lengths()

        # 框可能超出这一景的范围（武汉跨 4 个 tile，单景盖不住全市）。
        # 不裁剪的话 rasterio 会静默返回一条细带，看着"读成功了"，其实只剩 5%。
        c0, r0 = max(0, int(win.col_off)), max(0, int(win.row_off))
        c1 = min(src.width, int(win.col_off + win.width))
        r1 = min(src.height, int(win.row_off + win.height))
        if c1 <= c0 or r1 <= r0:
            raise ValueError(f"这个框完全不在 {src.name.split('/')[-1][:40]} 的覆盖范围内")
        covered = (c1 - c0) * (r1 - r0) / (win.width * win.height)
        if covered < 0.9:
            print(f"  ⚠ 框只有 {covered:.0%} 落在这一景里，剩下的是别的 tile，要拼接")
        win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)

        shape = (max(1, int(win.height) // down), max(1, int(win.width) // down))
        t = time.time()
        arr = src.read(1, window=win, out_shape=shape).astype("float32")
        prof = src.profile.copy()
        prof.update(
            width=arr.shape[1],
            height=arr.shape[0],
            transform=src.window_transform(win) * Affine.scale(down, down),
        )
        print(
            f"  {src.crs} {src.width}x{src.height} -> {arr.shape[1]}x{arr.shape[0]} px"
            f" @{10 * down}m，{time.time() - t:.1f}s"
        )
        return arr, prof


def main():
    t0 = time.time()
    print("[1] 检索 2020 年 8 月，云量 <10%")
    feats = search(BBOX_LONLAT, "2020-08-01", "2020-08-31")
    if not feats:
        raise SystemExit("没有可用影像，换个月份或放宽云量阈值")
    it = feats[0]
    p = it["properties"]
    print(f"    选中 {it['id']}")
    print(f"    日期 {p['datetime'][:10]}  平台 {p['platform']}  整景云量 {p['eo:cloud_cover']:.2f}%")

    print("[2] 签名并读取 B04(红) / B08(近红外)")
    red, prof = read_window(it["assets"]["B04"]["href"], BBOX_LONLAT)
    nir, _ = read_window(it["assets"]["B08"]["href"], BBOX_LONLAT)

    print("[3] 算 NDVI")
    ok = (red > 0) & (nir > 0)  # 0 = nodata，L2A 用 0 表示"这没数据"，不是黑
    ndvi = np.where(ok, (nir - red) / (nir + red + 1e-9), np.nan)
    v = ndvi[np.isfinite(ndvi)]
    print(f"    有效像元 {v.size:,} / {ndvi.size:,}（{v.size / ndvi.size:.1%}）")
    print(f"    NDVI 均值 {v.mean():.3f}  p5 {np.percentile(v, 5):.3f}  p95 {np.percentile(v, 95):.3f}")
    print(f"    负值占比 {(v < 0).mean():.1%}  <- 这些是水面，不要删")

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
