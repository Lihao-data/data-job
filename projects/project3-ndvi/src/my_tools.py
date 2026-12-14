"""一些比较有用得获取数据,处理数据的方法"""
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

# 这一行必须在 import rasterio 之前：GDAL 初始化之后再改环境变量就没用了。
# 作用是别让 GDAL 去列远程 COG 所在目录（一次几十个请求，很慢）。
os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"

import numpy as np
import rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rasterio.transform import Affine
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

# 设置全局字体,防止中文乱码或者不显示
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]

# STAC获取有什么数据,在哪里
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
# 数据临时通行证
SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "out"
#返回带元数据的影像条目,data["features","assets"],按照云层覆盖率从低到高排序
def search(bbox, start, end, cloud_lt=10, limit=20):
    """STAC 检索。返回 features 列表，按云量升序。"""
    body = {
        #数据集
        "collections": ["sentinel-2-l2a"],
        #范围,转换为json数组
        "bbox": list(bbox),
        #设置日期
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        #可以设置云层限制
        "query": {"eo:cloud_cover": {"lt": cloud_lt}},
        #返回多少条
        "limit": limit,
    }
    #发请求
    req = urllib.request.Request(
        #端点
        STAC,
        #body序列化成json字符串
        data=json.dumps(body).encode(),
        #告诉服务器,用的格式是字符串
        headers={"Content-Type": "application/json"}
    )
    #读入,设置timeout=60即为请求超时60秒就中止
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return sorted(data["features"],
                  #这里就是在f处传入一个数据,然后取出覆盖云层数据
                  key=lambda f: f["properties"]["eo:cloud_cover"])

#拿到的原始href是拿不到数据的,还需要找网站服务器签个字
def sign(href):
    """原始 href -> 带 SAS token 的临时地址（约 1 小时过期）。"""
    with urllib.request.urlopen(SIGN + urllib.parse.quote(href, safe=""), timeout=60) as r:
        return json.loads(r.read())["href"]


#最终拿到数据
def read_window(href, bbox_lonlat, down=2):
    """读任意 UTM 栅格里、经纬度框对应的那一块。返回 (数组, profile)。
    down=2 降采样指数,表示读出 20m（原图 10m 的一半）。
    """
    #打开COG,先签名,即sign(href)
    with rasterio.open(sign(href)) as src:
        # 关键：经纬度框必须先转成影像自己的投影坐标系，再算窗口,*即将四元组解包成四参数
        utm = transform_bounds("EPSG:4326", src.crs, *bbox_lonlat)
        #得到win是一个 Window(col_off, row_off, width, height)，表示“从第几列、第几行开始，取多宽多高”。
        win = from_bounds(*utm, src.transform).round_offsets().round_lengths()

        # 框可能超出这一景的范围（武汉跨 4 个 tile，单景盖不住全市）。,以下可实现
        # 不裁剪的话 rasterio 会静默返回一条细带，看着"读成功了"，其实只剩 5%。

        #这里是在0与其最小行列间取最大
        c0, r0 = max(0, int(win.col_off)), max(0, int(win.row_off))
        #这里则是在一景的最大长与宽与框的范围取最小值
        c1 = min(src.width, int(win.col_off + win.width))
        r1 = min(src.height, int(win.row_off + win.height))
        if c1 <= c0 or r1 <= r0:
            raise ValueError(f"这个框完全不在 {src.name.split('/')[-1][:40]} 的覆盖范围内")
        covered = (c1 - c0) * (r1 - r0) / (win.width * win.height)
        if covered < 0.9:
            print(f"  ⚠ 框只有 {covered:.0%} 落在这一景里，剩下的是别的 tile，要拼接")
        #重建窗口
        win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)

        #降采样,这里除2是长和宽是行列数,因此分别除了2后,也就导致像素数量变成原来的1/4了
        shape = (max(1, int(win.height) // down), max(1, int(win.width) // down))
        t = time.time()
        #1为第一个波段,设置窗口,设置像素shape,转浮点
        arr = src.read(1, window=win, out_shape=shape).astype("float32")
        #profile存储的是这个数据的元数据,由于我们已经修改了分辨率,则这个也要改,必须得单独复制一个
        prof = src.profile.copy()
        prof.update(
            width=arr.shape[1], #宽修改为arr的宽
            height=arr.shape[0],
            transform=src.window_transform(win) * Affine.scale(down, down),
        )
        print(
            f"  {src.crs} {src.width}x{src.height} -> {arr.shape[1]}x{arr.shape[0]} px"
            #两次取时间即可获取用了多少时间
            f" @{10 * down}m，{time.time() - t:.1f}s"
        )
        return arr, prof

"""计算方法"""
def my_ndvi(red,nir):
    """根据输入的两个波段值计算ndvi,返回的是numpy数组"""
    ok = (red > 0) & (nir > 0)  # 0 = nodata，L2A 用 0 表示"这没数据"，不是黑
    ndvi = np.where(ok, (nir - red) / (nir + red + 1e-9), np.nan)
    # np.isfinite()是检查数字是否正常,返回的是布尔值,而ndvi[np.isfinite(ndvi)]则是只保留true的地方
    v = ndvi[np.isfinite(ndvi)]
    #:,是说数字要加千分位分隔符
    print(f"    有效像元 {v.size:,} / {ndvi.size:,}（{v.size / ndvi.size:.1%}）")
    print(f"    NDVI 均值 {v.mean():.3f}  p5 {np.percentile(v, 5):.3f}  p95 {np.percentile(v, 95):.3f}")
    print(f"    负值占比 {(v < 0).mean():.1%}  <- 这些是水面，不要删")
    return ndvi,v

def one_district(arr, mask):
    """给对应区域叠加掩膜,实现区域划分"""
    #已经变成了一维数组
    ndvi_district = arr[mask]
    return ndvi_district[np.isfinite(ndvi_district)]

def statistic(masks,arr,year):
    rows = []
    for adcode, name, m in masks:
        #一维
        v = one_district(arr, m)
        # 如果区域过小,则是有问题的,需要排除（但不能静默丢：少一行就看不出是哪个区没了）
        if v.size < 100:
            print(f"  ⚠ {year} 年 {name} 只有 {v.size} 个有效像元，已跳过（掩膜 {int(m.sum())} 格）")
            continue
        rows.append({
            "adcode": adcode, "district": name, "year": year,
            "ndvi_p10": round(float(np.percentile(v, 10)), 4), "ndvi_p50": round(float(np.percentile(v, 50)), 4),
            "ndvi_p90": round(float(np.percentile(v, 90)), 4),
            "px": int(v.size), "area_km2": round(v.size * 0.04, 2),
            "ndvi_mean": round(float(v.mean()), 4),
            "water_share":round(float((v < 0.05).mean()),4),
            "coverage": round(float(v.size / m.sum()), 4),
        })
    return rows


"""绘图方法"""
def my_draw(ndvi,name):
    """出图"""
    OUT.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 9), dpi=150)
    im = ax.imshow(ndvi, cmap="RdYlGn", vmin=-0.4, vmax=0.8)
    ax.set_title(
        name,
        fontsize=10,
    )
    ax.set_xticks([])
    ax.set_yticks([])
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, label="NDVI")
    path = OUT / f"{name}.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)

