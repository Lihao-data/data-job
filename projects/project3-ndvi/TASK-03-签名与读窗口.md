# 任务书 03：签名 与 读窗口

> 两块分开做，各自独立可跑。**先 00c 后 00d，不要一起写。**
> 卡住按第 5 节提示分级取用，不要问"代码怎么写"。

---

## A. `00c_sign.py` —— 原始地址换临时地址

### 规格

| 项 | 值 |
|---|---|
| 方法 | GET（不传 `data`） |
| 地址 | `https://planetarycomputer.microsoft.com/api/sas/v1/sign?href=<转义后的原始地址>` |
| 输入 | 一景 B04 的原始 href（可以先硬编码，从 00b 的输出里抄一行） |
| 输出 | 打印原始地址前 60 字、签名后地址前 120 字 |

### 验收

- 状态码 200
- 打印出来的新地址里能看到 `?sv=` 和 `&sig=` 和 `&se=`
- 新地址长度明显长于原地址（多出 200+ 字符）

### 关键点（这三个不知道就写不出来）

1. **必须转义**：`urllib.parse.quote(href, safe="")`。原始地址自带 `?` `&` `/`，直接拼进去服务器会当成新参数，返回 400。
2. **不带 headers**：GET 不需要 `Content-Type`。
3. **返回是个 dict**：`json.loads(...)["href"]`，那个键就叫 `href`。

### 参考形状（不是答案，是接口）

```python
# 1. 原始 href（硬编码一行）
# 2. url = SIGN + quote(href, safe="")
# 3. with urlopen(url, timeout=60) as r:  d = json.loads(r.read())
# 4. print(d["href"][:120])
```

---

## B. `00d_read.py` —— 读一块窗口，算出 NDVI

### 规格

| 项 | 值 |
|---|---|
| 输入 | 00c 签名后的 B04、B08 地址（直接调 00c 里的函数，不重复写） |
| 窗口 | 主城区 `[114.30, 30.63, 114.50, 30.78]`（经纬度，WGS84） |
| 处理 | 读窗口 → 转 float32 → 算 NDVI → 剔掉 nodata |
| 输出 | 窗口 shape、有效像元数、NDVI min/max/mean、负值占比 |

**不出图、不写文件。** 只打印数字。

### 验收

- 窗口 shape 不是一条细带（两个维度都要上千）
- NDVI 均值落在 **0.20–0.40**
- 负值占比 **15%–25%**
- min 接近 −1，max 接近 0.9

### 四个坑，按严重程度排

**① uint16 相减会下溢（最致命）**

`nir - red` 如果两边都是 `uint16`，遇到水面（red > nir）结果是**回绕成 65535 量级的大正数**，NDVI 变成 0.99，水面全被算成最茂密的植被。

读出来第一件事：`.astype("float32")`。**两个数组都要转，不能只转一个。**

**② 经纬度框不能直接丢给 `from_bounds`**

影像自己的坐标系是 UTM（米），你手上是经纬度（度）。必须先转：

```python
utm = transform_bounds("EPSG:4326", src.crs, *bbox_lonlat)
win = from_bounds(*utm, src.transform)
```

顺序反了或者忘了这一步，窗口宽度会是 0 或者完全错位。

**③ 0 是 nodata，不是反射率 0**

L2A 边界外填 0。`(0-0)/(0+0)` 会算出 0 混进统计，把均值往下拽。算之前剔掉 `red<=0 or nir<=0` 的像元。

**④ 窗口可能超出单景范围**

单景 T50RKV 只覆盖 30.61°N 以北。框如果压到边界外，`read` 会**静默裁剪**，你拿到一条细带还以为成功了。**读之前先打印 shape。**

### 可选提速

`read(1, window=win, out_shape=(h//2, w//2))` 降到 20m，速度提升 15 倍（实测 60.5s → 11.6s），NDVI 均值只差 0.002。第一版可以先不降，跑通了再加。

---

## 5. 提示分级

**一级 · 定位**

- 不知道函数在哪 → `from rasterio.warp import transform_bounds`、`from rasterio.windows import from_bounds`
- 不知道 `src.crs` 是什么 → 先 `print(src.crs)`，会看到 `EPSG:32650`
- 不知道 NDVI 公式 → `(nir - red) / (nir + red)`

**二级 · 报错对照**

| 现象 | 原因 |
|---|---|
| `HTTP Error 400`（00c） | 忘了 `quote`，或 `safe=""` 漏了 |
| `KeyError: 'href'` | 返回 JSON 的键不是你想的那个，先 `print(d.keys())` |
| `zero-size array to reduction` | 窗口宽度是 0，`transform_bounds` 那步没做或参数顺序错 |
| NDVI 全在 0.9 附近 | uint16 下溢，`.astype("float32")` 漏了 |
| NDVI 均值 0.05 左右 | 剔 nodata 没做，或者窗口根本不是陆地 |
| 读得极慢（60s+） | 正常，10m 全分辨率。要快就加 `out_shape` |

**三级 · 骨架（不到最后别看）**

```python
# with rasterio.open(href) as src:
#     utm = transform_bounds("EPSG:4326", src.crs, *bbox)
#     win = from_bounds(*utm, src.transform)
#     red = src.read(1, window=win).astype("float32")
#     print(win, red.shape)
# NDVI：(nir - red) / (nir + red + 1e-9)
# 掩膜：(red > 0) & (nir > 0)
```

## 6. 时间盒

- 9:50–10:30 `00c`（10 行，不该超过 40 分钟）
- 10:30–11:40 `00d`
- 11:40 交两个数字：签名地址有没有 `sig=`、NDVI 均值是多少

卡住 10 分钟没进展就来找我，说清：报错原文、第几行、试过什么。
