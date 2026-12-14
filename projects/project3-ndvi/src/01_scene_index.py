"""项目3 第2块：9 年影像索引表。

产出一行 = 一景 = 一组 B04/B08/SCL 的原始远程地址。
只检索、不下载。签名地址不写进表（约 1 小时过期，存了明天全 403）。

用法：
    python src/01_scene_index.py
"""

import json
import re
import urllib.request
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "data" / "scene_index.csv"

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
BBOX = [113.69, 29.96, 115.09, 31.37]  # 武汉全市，[西, 南, 东, 北]
YEARS = range(2016, 2025)               # 2015 年 6-9 月云量<20% 的景数为 0，故从 2016 起
TILE_PAT = re.compile(r"_T(\d{2})([A-Z]{3})_")

COLUMNS = [
    "item_id", "date", "platform", "cloud_cover", "utm_zone",
    "tile", "b04_href", "b08_href", "scl_href",
    "processing_baseline", "boa_offset",
]

# processing baseline >= 04.00（2022-01-25 起）的 L2A 产品，DN 整体加了 1000，
# 用来避免反射率出现负值。不减掉这一千，NDVI 会被压向 0，2022 年之后看起来像"变绿放缓"，
# 其实是格式换了口径。分辨率 200m 挡不住这种系统性偏差。
OFFSET_BASE = 4.00
OFFSET_DN = 1000
OFFSET_START = "2022-01-25"


def search(year, cloud_lt=20, limit=500):
    """查一年的夏季影像。实测每年最多 103 景，limit=500 一次取完，不需要分页。"""
    body = {
        "collections": ["sentinel-2-l2a"],
        "bbox": BBOX,
        "datetime": f"{year}-06-01T00:00:00Z/{year}-09-30T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": cloud_lt}},
        "limit": limit,
    }
    req = urllib.request.Request(
        STAC,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())["features"]


def to_row(f):
    """一景 -> 一行。

    缺 B04/B08/SCL 任一景直接返回 None，由调用方跳过；不硬塞空值，否则问题拖到读图时才炸。
    """
    p = f["properties"]
    assets = f["assets"]
    if not {"B04", "B08", "SCL"} <= set(assets):
        return None

    m = TILE_PAT.search(f["id"])
    zone, code = m.group(1), m.group(2)

    # baseline 优先读官方字段；个别老景没这个 key，就退回按日期判断（04.00 的上线日）
    baseline = p.get("s2:processing_baseline")
    if baseline is None:
        baseline = OFFSET_BASE if p["datetime"][:10] >= OFFSET_START else 3.0
    baseline = float(baseline)
    offset = OFFSET_DN if baseline >= OFFSET_BASE else 0

    return {
        "item_id": f["id"],
        "date": p["datetime"][:10],
        "platform": p["platform"],
        "cloud_cover": p["eo:cloud_cover"],
        "utm_zone": zone,
        "tile": zone + code,
        "b04_href": assets["B04"]["href"],
        "b08_href": assets["B08"]["href"],
        "scl_href": assets["SCL"]["href"],
        "processing_baseline": f"{baseline:.2f}",
        "boa_offset": offset,
    }


def main():
    rows = []
    for y in YEARS:
        feats = search(y)
        got = []
        for f in feats:
            row = to_row(f)
            if row is None:
                print(f"    ! 跳过缺波段的一景：{f['id'][:40]}")
                continue
            # 双路校验：正则提取的 tile 必须等于官方字段 s2:mgrs_tile
            official = f["properties"].get("s2:mgrs_tile")
            if official and row["tile"] != official:
                raise ValueError(f"tile 解析不一致：{row['tile']} vs {official}")
            got.append(row)
        rows.extend(got)
        print(f"{y}: {len(feats)} 景（可用 {len(got)}）")

    df = pd.DataFrame(rows, columns=COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, encoding="utf-8-sig")

    print(f"\n总行数 {len(df)}  ->  {OUT}")
    print("utm_zone 分布：", df["utm_zone"].value_counts().to_dict())
    print("tile 分布：", df["tile"].value_counts().to_dict())
    print("boa_offset 分布：", df["boa_offset"].value_counts().to_dict())
    print("日期范围：", df["date"].min(), "~", df["date"].max())
    print("云量 p50/p95：", round(df["cloud_cover"].median(), 2),
          round(df["cloud_cover"].quantile(0.95), 2))
    print("\n前 3 行：")
    print(df.head(3)[["item_id", "date", "tile", "cloud_cover"]].to_string(index=False))


if __name__ == "__main__":
    main()
