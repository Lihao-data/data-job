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
#坐标,元组
BBOX_LONLAT = (114.30, 30.63, 114.50, 30.78)
#STAC获取有什么数据,在哪里
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
#数据临时通行证
SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="
# 窗口：汉口 + 武昌北部 + 长江。经纬度，WGS84。
# 注意这块框不是随便选的：单景 tile T50RKV 只覆盖 30.61°N 以北，
# 我把框压到 30.63–30.78 才让整块都落在这一景里。全市做不到——武汉跨 2 个 UTM 带、4 个 tile。
#设置全局字体,防止乱码或者不显示
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]

def search_one(year):
    body = {
        #数据集
        "collections" :["sentinel-2-l2a"],
        #范围,转化为list
        "bbox":[113.70, 30.35, 114.65, 31.00], # 西, 南, 东, 北
        "datetime":  f"{year}-06-01T00:00:00Z/{year}-09-30T23:59:59Z",  # 起/止，Z 不能省
        "query":     {"eo:cloud_cover": {"lt": 20}},
        "limit":500,
    }
    #发送请求
    req = urllib.request.Request(
        #端点
        STAC,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        status = resp.status
        print('status:', status)
        return json.loads(resp.read())
def sign(href):
    with urllib.request.urlopen(SIGN + urllib.parse.quote(href,safe='')) as r:
        return json.loads(r.read())["href"]

def read_window(href, bbox_lonlat, down=2):
    with rasterio.open(sign(href)) as src:
        #接下来的关键是框出正确的位置,其实就是我们的范围与这一景图的范围相交,首先是坐标系变换,参数里第一个是当前的坐标系,第二个是要转换的坐标系
        utm = transform_bounds("EPSG:4326", src.crs, *bbox_lonlat)
        #将变换后的框坐标转换为Window(col_off, row_off, width, height)，表示“从第几列、第几行开始，取多宽多高”。
        #src.transform是src提供的由坐标转换为行列号的方法,offsets是起始值取整,lengths是末尾行列号取整
        win = from_bounds(*utm,src.transform).round_offsets().round_lengths()
        #接下来就是正式相交,初始取最大,终点取最小
        c0 = max(0,win.col_off)
        r0 = max(0,win.row_off)
        #注意这里win的长与宽一定要加上起点才行
        c1 = min(src.width,int(win.width+win.col_off))
        r1 = min(src.height,int(win.height+win.row_off))
        #检查框是否正确
        if c1 <= c0 or r1 <= r0:
            raise ValueError(f"这个框完全不在 {src.name.split('/')[-1][:40]} 的覆盖范围内")
        covered = (c1 - c0) * (r1 - r0) / (win.width * win.height) #覆盖率
        if covered < 0.9:
            print(f"  ⚠ 框只有 {covered:.0%} 落在这一景里，剩下的是别的 tile，要拼接")
        #重建窗口
        win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
        #降采样
        down = 2 #采样的倍数
        shape = (max(1, int(win.height) // down), max(1, int(win.width) // down))
        t = time.time() #记录时间
        arr = src.read(1, window=win, out_shape=shape).astype("float32")
        # profile存储的是这个数据的元数据,由于我们已经修改了分辨率,则这个也要改,必须得单独复制一个
        prof = src.profile.copy()
        prof.update(
            width=arr.shape[1],  # 宽修改为arr的宽
            height=arr.shape[0],
            transform=src.window_transform(win) * Affine.scale(down, down),
        )
        print(
            f"  {src.crs} {src.width}x{src.height} -> {arr.shape[1]}x{arr.shape[0]} px"
            # 两次取时间即可获取用了多少时间
            f" @{10 * down}m，{time.time() - t:.1f}s"
        )
        return arr, prof
def main():
    data = search_one(2016)
    feats = data["features"]
    it = feats[0]
    p = it["properties"]
    print(f"    选中{it['id']}")
    print(f"    日期{p['datetime']}  平台{p['platform']}  整景云量{p['eo:cloud_cover']:.2f}")
    href = sign(it["assets"]["B04"]["href"])
    #得到了签字后,才能正式打开,rasterio是读取栅格
    print("[2] 签名并读取 B04(红) / B08(近红外)")
    red, prof = read_window(it["assets"]["B04"]["href"], BBOX_LONLAT)
    nir, _ = read_window(it["assets"]["B08"]["href"], BBOX_LONLAT)
    print("[3] 算 NDVI")
    ok = (red > 0) & (nir > 0)  # 0 = nodata，L2A 用 0 表示"这没数据"，不是黑
    #np即numpy数组,去开始计算
    ndvi = np.where(ok, (nir - red) / (nir + red + 1e-9), np.nan)
    # np.isfinite()是检查数字是否正常,返回的是布尔值,而ndvi[np.isfinite(ndvi)]则是只保留true的地方
    v = ndvi[np.isfinite(ndvi)]
    #:,是说数字要加千分位分隔符
    print(f"    有效像元 {v.size:,} / {ndvi.size:,}（{v.size / ndvi.size:.1%}）")
    #求了平均值,第5百分位数(代指最小值),第95百分位数(代指最大值)
    print(f"    NDVI 均值 {v.mean():.3f}  p5 {np.percentile(v, 5):.3f}  p95 {np.percentile(v, 95):.3f}")
    print(f"    负值占比 {(v < 0).mean():.1%}  <- 这些是水面，不要删")


if __name__ == '__main__':
    main()
