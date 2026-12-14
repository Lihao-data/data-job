import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path
import pandas as pd
os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"  # 别让 GDAL 去列远程目录，很慢
from my_tools import search
from my_tools import sign
from my_tools import read_window
from my_tools import my_ndvi
from my_tools import my_draw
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
#设置全局字体,防止乱码或者不显示
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]

def search_one(bbox,year):
    body = {
        #数据集
        "collections" :["sentinel-2-l2a"],
        #范围,转化为list
        "bbox":list(bbox), # 西, 南, 东, 北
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
    # 读入,设置timeout=60即为请求超时60秒就中止
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return sorted(data["features"],
                  # 这里就是在f处传入一个数据,然后取出覆盖云层数据
                  key=lambda f: f["properties"]["eo:cloud_cover"])



def no_use():
    """暂时不使用的"""
    t0 = time.time()
    print("[1] 检索 2016 年 6月-9月，云量 <10%")
    feats = search_one(BBOX_LONLAT,2016)
    if not feats:
        raise SystemExit("没有可用影像，换个月份或放宽云量阈值")
    it = feats[0]
    p = it["properties"]
    print(f"    选中 {it['id']}")
    print(f"    日期 {p['datetime'][:10]}  平台 {p['platform']}  整景云量 {p['eo:cloud_cover']:.2f}%")
    print("[2] 签名并读取 B04(红) / B08(近红外) / scl(场景分类)")
    #red, prof = read_window(it["assets"]["B04"]["href"], BBOX_LONLAT)
    #nir, _ = read_window(it["assets"]["B08"]["href"], BBOX_LONLAT)
    #scl本身分辨率就是20m,因此down设置为1就行了
    #scl, _ = read_window(it["assets"]["SCL"]["href"], BBOX_LONLAT,1)
    #print(red.shape,scl.shape)

def main():
    df = pd.read_csv("D:/Develop/data-job/projects/project3-ndvi/data/scene_index.csv")
    IDS = ["S2A_MSIL2A_20200827T025551_R032_T50RKV_20200907T103348",
           "S2B_MSIL2A_20200901T025549_R032_T50RKV_20200907T222335"]
    #iloc就是把一行变成一列,然后列名就可以变成索引了
    rows = [df[df["item_id"] == i].iloc[0] for i in IDS]
    t0 = time.time()
    print("[1] 检索 2016 年 6月-9月，云量 <10%")
    red_a, prof_a = read_window(rows[0]["b04_href"], BBOX_LONLAT)
    nir_a, _ = read_window(rows[0]["b08_href"], BBOX_LONLAT)
    scl_a, _ = read_window(rows[0]["scl_href"] , BBOX_LONLAT, 1)
    print("[3] 算 NDVI")
    ndvi_a,v_a = my_ndvi(red_a,nir_a)
    BAD = [0, 1, 3, 8, 9, 10, 11]  # nodata/饱和/云影/中云/高云/卷云/雪
    #也就是逐个元素检查scl里的数据是否在BAD中,坏像素赋值成nan
    bad = np.isin(scl_a, BAD)
    ndvi_a[bad] = np.nan
    red_b, prof_b = read_window(rows[1]["b04_href"], BBOX_LONLAT)
    nir_b, _ = read_window(rows[1]["b08_href"], BBOX_LONLAT)
    scl_b, _ = read_window(rows[1]["scl_href"], BBOX_LONLAT, 1)
    ndvi_b,v_b = my_ndvi(red_b, nir_b)
    bad = np.isin(scl_b, BAD)
    ndvi_b[bad] = np.nan
    #stack是实现多个数据地堆叠
    stack = np.stack([ndvi_a, ndvi_b])  # 形状 (2, h, w)
    # 沿第 0 维（景的那一维）取中值,特别的,忽略nan,也就是以stack的第一个维去不断的取中值
    comp = np.nanmedian(stack, axis=0)
    my_draw(ndvi_a, 'ndvi_a')
    my_draw(ndvi_b, 'ndvi_b')
    my_draw(comp, 'comp')
    print('a的覆盖率:',np.isfinite(ndvi_a).mean())
    print('b的覆盖率:', np.isfinite(ndvi_b).mean())
    print('合成后的覆盖率:', np.isfinite(comp).mean())




if __name__ == "__main__":
    main()





