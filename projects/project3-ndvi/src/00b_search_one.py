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
BBOX_LONLAT = (114.30, 30.63, 114.50, 30.78)

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "out"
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
        raw = resp.read()
        return json.loads(raw)


def main():
    data = search_one(2016)
    feats = data["features"]
    print('len(feats):', len(feats))
    print('feats[0]["properties"]',feats[0]["properties"])
    for i in range(3):
        print('feats[i]["id"]:', feats[i]["id"])
    print('试验数据')
    print(type(data))  # dict
    print(list(data.keys()))  # ['type','links','features','numberReturned']
    print(type(data["features"]))  # list
    print(len(data["features"]))  # 27
    print(type(data["features"][0]))  # dict
    print(list(data["features"][0].keys()))
    print('原始href: ',data["features"][0]["assets"]["B04"]["href"])

if __name__ == "__main__":
    main()
