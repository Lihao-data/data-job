# 任务书 02：检索脚本 `00b_search_one.py`

> 目标：亲手写出「发一次 POST、拿回一份 JSON、看清里面结构」。
> **这是你第一次独立写网络请求代码。答案不在 `src/` 里，卡住了按第 5 节的提示分级取用。**

## 1. 交付物

`src/00b_search_one.py`，运行后打印：

1. 状态码与返回字节数
2. `2016 年 6-9 月、云量<20 的影像：27 景`
3. 一景的 `properties` 有哪些键
4. 前 3 个 `item_id`

**不写 CSV、不循环 9 年、不 import pandas/rasterio/numpy。** 只做一件事。

## 2. 接口契约（只需要知道这三个函数）

| 函数 | 签名 | 返回什么 |
|---|---|---|
| `urllib.request.Request(url, data=..., headers=...)` | `data` 必须是 `bytes` | 一个请求对象。**传了 `data` 就是 POST** |
| `urllib.request.urlopen(req, timeout=90)` | — | 可当上下文管理器用；`.read()` 得 `bytes`，`.status` 得数字 |
| `json.loads(bytes)` | — | 解析后的 `dict` |

其余参数一律查第 4 节，不要另找库。

## 3. 骨架（只有注释，实现你自己填）

```python
# 常量区：接口地址、bbox、年份
#
# def search(year):
#     1) 组 body：五个键 collections / bbox / datetime / query / limit
#     2) json.dumps(body).encode() 装进 Request，带上 Content-Type 头
#     3) with urlopen(...) 拿 status 和 raw
#     4) return json.loads(raw)
#
# 主程序：
#     data = search(2016)
#     feats = data["features"]
#     打印 len(feats)、feats[0]["properties"] 的键、前 3 个 feats[i]["id"]
```

## 4. 参数速查（照抄，不要自己发明）

```
接口地址  https://planetarycomputer.microsoft.com/api/stac/v1/search
bbox      [113.70, 30.35, 114.65, 31.00]      # 西, 南, 东, 北
datetime  "2016-06-01T00:00:00Z/2016-09-30T23:59:59Z"   # 起/止，Z 不能省
query     {"eo:cloud_cover": {"lt": 20}}
limit     500
头部       {"Content-Type": "application/json"}
```

## 5. 提示分级（先只看一级，不够再看下一级）

**一级 · 定位**

- 卡在"不知道 body 写什么" → 见第 4 节，五个键一个不多
- 卡在"不知道返回的 dict 长什么样" → 先 `print(data.keys())`，再 `print(data["features"][0].keys())`
- 卡在"不知道 id 从哪取" → `features` 是列表，每个元素的 `"id"` 键就是

**二级 · 报错对照**

| 报错 / 现象 | 原因 |
|---|---|
| `HTTP Error 400` | 缺 `Content-Type` 头，或 bbox 顺序错，或 datetime 少了 `Z` |
| `HTTP Error 403` | 地址路径写错（这段接口不需要签名，403 基本就是路径问题） |
| `TypeError: 'bytes' object is not subscriptable` | 忘了 `json.loads`，直接拿 `raw["features"]` 了 |
| `KeyError: 'features'` | `json.loads` 没做，或者 body 里的键名拼错被服务端无视了 |
| 打印出 `0 景` | datetime 区间写错（年份没拼进去），或 bbox 越界 |
| `UnicodeEncodeError` | 控制台编码问题，不是你的逻辑错，设 `PYTHONIOENCODING=utf-8` |

**三级 · 结构示意（不到最后别看）**

```
data
├── "features": [ 一景, 一景, ... ]
│      ├── "id"          字符串
│      ├── "properties"  {datetime, platform, eo:cloud_cover, ...}
│      └── "assets"      {B04: {href: ...}, B08: ..., SCL: ...}
└── "numberReturned"
```

## 6. 自查清单（交之前逐条打勾）

- [ ] 打印出 `27 景`
- [ ] 打印出 3 个形如 `S2A_MSIL2A_20160917T025542_R032_T50RKV_...` 的串
- [ ] 文件里没有 `pandas`、`rasterio`、`numpy`
- [ ] 没有把 9 年循环写进去
- [ ] 能说出为什么传 `data` 参数就是 POST

## 7. 时间盒

- 20:10–20:30 第一段：把 `search()` 写出来，能拿到 dict 就算过
- 20:30–20:45 第二段：打印结构，凑齐四项输出
- 卡住 10 分钟没有进展就问我，**只描述报错原文和你已经试过什么**，不要问"代码怎么写"
