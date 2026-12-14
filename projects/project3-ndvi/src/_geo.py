"""坐标工具：GCJ-02（火星坐标）-> WGS-84。

为什么必须有这个文件：
    data/wuhan_districts.geojson 来自阿里 DataV，坐标系是 **GCJ-02**（国内地图的
    加密坐标）。而 Sentinel-2 影像和 EPSG:32650 网格是 **WGS-84**。两者在武汉相差
    约 500 米 —— 也就是 5 个 100m 像元。不转换直接裁，等于把每个区的边界平移半公里，
    沿江的几个区（武昌、汉阳、青山）会把长江算进/算出自己的均值。

用法：
    from _geo import load_districts
    districts = load_districts("data/wuhan_districts.geojson")
    # -> [{"adcode": 420102, "name": "江岸区", "geometry": {...WGS84 GeoJSON...}}, ...]
"""

import json
import math

# Krasovsky 1940 椭球参数，GCJ-02 加密算法用的就是这两个常数
_A = 6378245.0
_EE = 0.00669342162296594323


def _out_of_china(lon, lat):
    return not (73.66 < lon < 135.05 and 3.86 < lat < 53.55)


def _transform_lat(x, y):
    ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    ret += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
    ret += (160.0 * math.sin(y / 12.0 * math.pi) + 320 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
    return ret


def _transform_lon(x, y):
    ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    ret += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
    ret += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
    return ret


def gcj02_to_wgs84(lon, lat):
    """一个点：GCJ-02 经纬度 -> WGS-84 经纬度。"""
    if _out_of_china(lon, lat):
        return lon, lat
    dlat = _transform_lat(lon - 105.0, lat - 35.0)
    dlon = _transform_lon(lon - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = 1 - _EE * math.sin(radlat) ** 2
    sqrtmagic = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((_A * (1 - _EE)) / (magic * sqrtmagic) * math.pi)
    dlon = (dlon * 180.0) / (_A / sqrtmagic * math.cos(radlat) * math.pi)
    return lon - dlon, lat - dlat


def _walk(coords):
    """递归处理 GeoJSON 嵌套的坐标数组：[[[lon,lat],...],...]。"""
    if coords and isinstance(coords[0], (int, float)):
        lon, lat = coords[0], coords[1]
        return list(gcj02_to_wgs84(lon, lat))
    return [_walk(c) for c in coords]


def load_districts(path, to_wgs84=True):
    """读区县边界，返回 [{"adcode", "name", "geometry"}, ...]，几何已转成 WGS-84。"""
    with open(path, encoding="utf-8") as f:
        gj = json.load(f)

    out = []
    for feat in gj["features"]:
        geom = feat["geometry"]
        coords = _walk(geom["coordinates"]) if to_wgs84 else geom["coordinates"]
        out.append({
            "adcode": int(feat["properties"]["adcode"]),
            "name": feat["properties"]["name"],
            "geometry": {"type": geom["type"], "coordinates": coords},
        })
    return out


if __name__ == "__main__":
    # 自检：武汉市政府附近一个点，偏移应该在 0.005 度量级（约 500m）
    lon, lat = 114.3055, 30.5928
    w_lon, w_lat = gcj02_to_wgs84(lon, lat)
    print(f"GCJ-02 ({lon:.4f}, {lat:.4f})")
    print(f"WGS-84 ({w_lon:.6f}, {w_lat:.6f})")
    print(f"偏移 经向 {(lon - w_lon) * 111320 * math.cos(math.radians(lat)):.0f} m，"
          f"纬向 {(lat - w_lat) * 110540:.0f} m")

    ds = load_districts("data/wuhan_districts.geojson")
    print(f"\n{len(ds)} 个区：")
    for d in ds:
        print(f"  {d['adcode']}  {d['name']}")
