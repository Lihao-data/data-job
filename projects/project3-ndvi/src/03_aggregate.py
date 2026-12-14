"""项目3 第三步：把 9 张年度 NDVI 图按 13 个行政区聚合，输出 district_year.csv（117 行）。"""
from pathlib import Path

import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom

from _geo import load_districts
from my_tools import statistic

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "out"


def main():
    all_rows = []
    districts = load_districts(BASE / "data" / "wuhan_districts.geojson")
    for year in range(2016, 2025):
        with rasterio.open(OUT / f"ndvi_{year}.tif") as src:
            # 一个区一张掩膜。invert=True 的含义是「区内为 True、区外为 False」
            masks = []
            for d in districts:
                g = transform_geom("EPSG:4326", src.crs, d["geometry"])
                m = geometry_mask([g], src.shape, src.transform, invert=True)
                masks.append((d["adcode"], d["name"], m))
            arr = src.read(1)
            rows = statistic(masks, arr, year)
            all_rows.extend(rows)
            print(f"已处理 {year} 年：{len(rows)} 个区")

    df = pd.DataFrame(all_rows)
    print("列:", list(df.columns))
    print("行数:", len(df))
    print(df.groupby("year")["area_km2"].sum())
    df.to_csv(OUT / "district_year.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
