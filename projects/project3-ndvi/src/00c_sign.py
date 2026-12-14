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
#STAC获取有什么数据,在哪里
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
#数据临时通行证
SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="
# 窗口：汉口 + 武昌北部 + 长江。经纬度，WGS84。
# 注意这块框不是随便选的：单景 tile T50RKV 只覆盖 30.61°N 以北，
# 我把框压到 30.63–30.78 才让整块都落在这一景里。全市做不到——武汉跨 2 个 UTM 带、4 个 tile。
#设置全局字体,防止乱码或者不显示
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]

def sign(href):
    with urllib.request.urlopen(SIGN + urllib.parse.quote(href,safe='')) as r:
        return json.loads(r.read())["href"]

def main():
    href = "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/50/R/KV/2016/09/17/S2A_MSIL2A_20160917T025542_N0212_R032_T50RKV_20210213T014407.SAFE/GRANULE/L2A_T50RKV_A006464_20160917T030353/IMG_DATA/R10m/T50RKV_20160917T025542_B04_10m.tif"
    sign_01 = sign(href)
    print(urllib.parse.quote(href,safe="")[:80])
    with urllib.request.urlopen(SIGN + urllib.parse.quote(href, safe='')) as r:
        d = json.loads(r.read())
        print(r.status)
        print(d.keys())
        print(d["href"][-80:])



if __name__ == "__main__":
    main()
