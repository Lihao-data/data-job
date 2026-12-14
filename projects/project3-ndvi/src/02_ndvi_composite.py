"""项目3 第3块：单年 NDVI 中值合成。

读 data/scene_index.csv 中某一年所有景 → 逐景读全市窗口（降到 100m）
→ SCL 逐像元去云 → 重投影到统一网格（EPSG:32650 / 100m）
→ 同年多景中值合成 → out/ndvi_YYYY.tif + png

用法：
    python src/02_ndvi_composite.py 2020        # 只做一年，用该年全部景
    python src/02_ndvi_composite.py 2020 --top 6  # 每年每 tile 只取云量最低 6 景
    python src/02_ndvi_composite.py all --top 6   # 9 年批量，口径一致
"""

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"  # 别让 GDAL 列远程目录
os.environ["GDAL_HTTP_MAX_RETRY"] = "3"
os.environ["GDAL_HTTP_RETRY_DELAY"] = "1"
# GDAL 内部的解压/请求线程池不是线程安全的：Python 线程池再叠一层，
# 会在 Windows 上触发 heap corruption（退出码 0xC0000374，日志无 traceback 直接消失）。
# 关掉 GDAL 自己的线程，只保留 Python 这一层的并发。
os.environ["GDAL_NUM_THREADS"] = "1"

import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import from_bounds

BASE = Path(__file__).resolve().parent.parent
INDEX = BASE / "data" / "scene_index.csv"
OUT = BASE / "out"

BBOX = (113.69, 29.96, 115.09, 31.37)   # 武汉全市，由 13 区边界实测得出
RES = 200                     # 目标分辨率，米
TGT_CRS = "EPSG:32650"        # 统一到 50N 带，49N 的景重投影过来
SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="
WORKERS = int(os.environ.get("NDVI_WORKERS", "1"))
# 默认 1 = 串行。原因不是限流（4 路不会 429），是 Windows 上 4 路并发跑 20 景以上
# 会随机崩在 heap corruption（0xC0000374），日志停在半截、没有任何 Python 报错。
# 剩下只有 4 年 × 21 景，串行 21 分钟，比"跑一半崩了重来"划算。
# 要试并发就 NDVI_WORKERS=3，别超过 4。
RETRY_CODES = (429, 500, 502, 503)

# 试跑用后缀：输出写成 ndvi_2024_t8.tif，正式结果 ndvi_2024.tif 不被覆盖。
# 用来对比"每 tile 取几景"对覆盖率的影响，不动已经跑好的正式文件。
SUFFIX = os.environ.get("NDVI_SUFFIX", "")

_SIGNED = {}
_SIGN_LOCK = threading.Lock()

# 剔除的 SCL 类别：nodata / 饱和 / 云影 / 中概率云 / 高概率云 / 卷云 / 雪
# 保留：2 暗区 / 4 植被 / 5 裸土 / 6 水 / 7 未分类低概率
BAD_SCL = np.array([0, 1, 3, 8, 9, 10, 11], dtype="uint8")


def sign(href):
    """原始地址 -> 签名地址。同一 href 只签一次（并发下加锁）。"""
    with _SIGN_LOCK:
        if href in _SIGNED:
            return _SIGNED[href]
    for attempt in range(4):
        try:
            with urllib.request.urlopen(
                SIGN + urllib.parse.quote(href, safe=""), timeout=60
            ) as r:
                url = json.loads(r.read())["href"]
            with _SIGN_LOCK:
                _SIGNED[href] = url
            return url
        except urllib.error.HTTPError as e:
            if e.code in RETRY_CODES and attempt < 3:
                time.sleep(3 * 2 ** attempt)   # 3s / 6s / 12s 退避
                continue
            raise


def target_grid():
    """全市经纬度框 -> 32650 带的 100m 规则网格。"""
    l, b, r, t = transform_bounds("EPSG:4326", TGT_CRS, *BBOX)
    w = int(round((r - l) / RES))
    h = int(round((t - b) / RES))
    return Affine(RES, 0, l, 0, -RES, t), w, h


def read_to_grid(href, tgt_transform, tgt_w, tgt_h, resampling):
    """带重试的读窗口：429 / 5xx 退避后重试，别让一景失败毁掉整年。"""
    for attempt in range(4):
        try:
            return _read_once(href, tgt_transform, tgt_w, tgt_h, resampling)
        except urllib.error.HTTPError as e:
            if e.code in RETRY_CODES and attempt < 3:
                time.sleep(3 * 2 ** attempt)
                continue
            raise


def _read_once(href, tgt_transform, tgt_w, tgt_h, resampling):
    """读一景一块，重投影到统一 100m 网格。空洞填 nan。"""
    dst = np.full((tgt_h, tgt_w), np.nan, dtype="float32")
    with rasterio.open(sign(href)) as src:
        # 经纬度框必须换成影像自己的投影坐标，再算窗口
        utm = transform_bounds("EPSG:4326", src.crs, *BBOX)
        win = from_bounds(*utm, src.transform).round_offsets().round_lengths()

        # 框可能超出这一景，静默裁剪会给你一条细带，所以显式裁并检查
        c0, r0 = max(0, int(win.col_off)), max(0, int(win.row_off))
        c1 = min(src.width, int(win.col_off + win.width))
        r1 = min(src.height, int(win.row_off + win.height))
        if c1 <= c0 or r1 <= r0:
            return None
        win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)

        # 直接读到目标网格大小，省一次内存拷贝；再 reproject 做真正的对齐
        out_w = max(1, int(round(win.width * src.res[0] / RES)))
        out_h = max(1, int(round(win.height * src.res[1] / RES)))
        arr = src.read(1, window=win, out_shape=(out_h, out_w), resampling=resampling)

        src_transform = src.window_transform(win) * Affine.scale(
            win.width / out_w, win.height / out_h
        )
        reproject(
            source=arr,
            destination=dst,
            src_transform=src_transform,
            src_crs=src.crs,
            dst_transform=tgt_transform,
            dst_crs=TGT_CRS,
            resampling=resampling,
            src_nodata=0,
            dst_nodata=np.nan,
            init_dest_nodata=False,
        )
    return dst


def one_scene(args):
    """一景 -> 一张 100m 的 NDVI 图（云已剔除，无效为 nan）。"""
    row, tgt_transform, tgt_w, tgt_h = args
    tag = f"{row['date']} {row['tile']}"
    try:
        red = read_to_grid(row["b04_href"], tgt_transform, tgt_w, tgt_h, Resampling.bilinear)
        nir = read_to_grid(row["b08_href"], tgt_transform, tgt_w, tgt_h, Resampling.bilinear)
        scl = read_to_grid(row["scl_href"], tgt_transform, tgt_w, tgt_h, Resampling.nearest)
        if red is None or nir is None or scl is None:
            return tag, None

        # 顺序不能乱：先认 DN=0 这个 nodata，再减 boa_offset，最后才算 NDVI。
        # 反过来（先减 1000）水面 DN≈1054 会变成 54，而老景的水面 DN 本来就是 54，
        # 一旦把"减完 <=0 的当坏值删掉"，2022 年以后的水面就整片消失。
        red[red <= 0] = np.nan          # 0 是 nodata，不是反射率 0
        nir[nir <= 0] = np.nan
        off = int(row["boa_offset"]) if "boa_offset" in row.index else 0
        if off:
            red = red - off
            nir = nir - off
            red[red <= 0] = np.nan
            nir[nir <= 0] = np.nan
        with np.errstate(invalid="ignore", divide="ignore"):
            ndvi = (nir - red) / (nir + red)
        ndvi[~np.isfinite(ndvi)] = np.nan

        # 逐像元去云：SCL 标成云/云影/雪的格子整格作废
        bad = np.isin(np.nan_to_num(scl, nan=0).astype("uint8"), BAD_SCL)
        ndvi[bad] = np.nan

        valid = int(np.isfinite(ndvi).sum())
        print(f"  {tag}  有效 {valid / ndvi.size:5.1%}")
        return tag, ndvi
    except Exception as e:
        print(f"  ! {tag} 失败：{type(e).__name__}: {str(e)[:60]}")
        return tag, None


def select_year(df, year, top=None):
    """取一年的景。top=N 时按 tile 分组，每 tile 取云量最低的 N 景。

    为什么按 tile 分层而不是按年一刀切：四个 tile 的景数差很多（2022 年 103 景，
    2020 年 35 景），按年取前 N 会让某个 tile 一景都不剩，合成后整块地是洞。
    """
    sub = df[df["date"].str.startswith(str(year))].copy()
    if sub.empty:
        return sub
    if top:
        sub = (sub.sort_values(["tile", "cloud_cover"])
                  .groupby("tile", group_keys=False)
                  .head(top))
    return sub.sort_values("date").reset_index(drop=True)


def main(year=None, top=None):
    df = pd.read_csv(INDEX)
    if year is None:
        years = sorted(int(y) for y in df["date"].str[:4].unique())
    else:
        years = [year]

    summary = []
    for y in years:
        row = run_one(df, y, top)
        if row:
            summary.append(row)

    if len(summary) > 1:
        s = pd.DataFrame(summary)
        path = OUT / "ndvi_yearly_summary.csv"
        s.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"\n已写 {path}")
        print(s.to_string(index=False))


def run_one(df, year, top=None):
    sub = select_year(df, year, top)
    if sub.empty:
        print(f"{year} 年没有影像，跳过")
        return None

    OUT.mkdir(parents=True, exist_ok=True)
    tif = OUT / f"ndvi_{year}{SUFFIX}.tif"
    if tif.exists():
        print(f"{year} 年已有 {tif.name}，跳过（要重跑先删掉它）")
        return None

    tgt_transform, tgt_w, tgt_h = target_grid()
    print(f"\n===== {year} 年：{len(sub)} 景，目标网格 {tgt_w}x{tgt_h} @ {RES}m ({TGT_CRS}) =====")
    print(f"tile 分布：{sub['tile'].value_counts().to_dict()}")

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        results = list(ex.map(one_scene, [(r, tgt_transform, tgt_w, tgt_h) for _, r in sub.iterrows()]))

    stack = [a for _, a in results if a is not None]
    print(f"\n成功 {len(stack)} / {len(sub)} 景，用时 {time.time() - t0:.0f}s")

    if not stack:
        print("没有一景成功，跳过这一年")
        return None

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        comp = np.nanmedian(np.stack(stack), axis=0)

    cov = np.isfinite(comp).mean()
    stats = dict(
        year=year,
        scenes_used=len(stack),
        scenes_total=len(sub),
        coverage=round(float(cov), 4),
        ndvi_mean=round(float(np.nanmean(comp)), 4),
        ndvi_p5=round(float(np.nanpercentile(comp, 5)), 4),
        ndvi_p95=round(float(np.nanpercentile(comp, 95)), 4),
    )
    print(f"合成后有效覆盖 {cov:.1%}，NDVI 均值 {stats['ndvi_mean']:.3f}，"
          f"p5 {stats['ndvi_p5']:.3f}，p95 {stats['ndvi_p95']:.3f}")

    profile = {
        "driver": "GTiff", "dtype": "float32", "count": 1,
        "width": tgt_w, "height": tgt_h, "crs": TGT_CRS,
        "transform": tgt_transform, "nodata": np.nan, "compress": "deflate",
    }
    with rasterio.open(tif, "w", **profile) as dst:
        dst.write(comp.astype("float32"), 1)
    print(f"已写 {tif}")

    # 预览图：不出色标细节，只为肉眼确认"长江和湖是暗的"
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 5.6), dpi=150)
    im = ax.imshow(comp, cmap="RdYlGn", vmin=-0.2, vmax=0.8)
    ax.set_title(f"Wuhan NDVI composite {year}  ({RES}m, SCL-masked, median of {len(stack)} scenes)")
    ax.set_axis_off()
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, label="NDVI")
    png = OUT / f"ndvi_{year}{SUFFIX}.png"
    fig.savefig(png, bbox_inches="tight")
    plt.close(fig)
    print(f"已写 {png}")
    return stats


if __name__ == "__main__":
    args = sys.argv[1:]
    year = None if (not args or args[0] == "all") else int(args[0])
    top = int(args[args.index("--top") + 1]) if "--top" in args else None
    main(year, top)
