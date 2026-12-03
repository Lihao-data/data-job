# Day 8 · pandas 起步

> 2026-12-02 · W1 最后一天 · 白天 SQL 收尾（会话统计 / 时间函数 / TTFO），晚上 pandas 从零起步
> 环境：`D:\Develop\Python\python.exe`（3.14.7）+ pandas 3.1.2 + PyCharm 项目内 venv + MySQL 8.0.44 `practice` 库

---

## 〇、今天的三条主线

1. **SQL 收尾**——会话划分与统计、TTFO、时间函数 8 连（4/8，四个错点见第七节）。
2. **把 Python 环境真正打通**——一晚上有三分之二的时间耗在这里，踩的坑全部记在第一部分，以后不再重踩。
3. **pandas 起步**——从「DataFrame 是什么」到 `groupby` 方法链跑通，并且撞上了一个比语法重要得多的坑：排序与对齐。

---

## 一、环境：今天踩过的坑

### 1. 机器上有两个 Python，PATH 第一个不是你的

| 顺序 | 路径 | 版本 | pandas |
|---|---|---|---|
| 第 1 位 | `C:\Users\LH\.workbuddy\binaries\python\versions\3.13.12\python.exe` | 3.13.14 | **没有** |
| 第 2 位 | `D:\Develop\Python\python.exe` | 3.14.7 | 有，3.1.2 |

敲 `python` 走的是第 1 位（WorkBuddy 自带环境），所以报 `ModuleNotFoundError: No module named 'pandas'`。

教训：**`ModuleNotFoundError` 的第一反应应该是查 `sys.executable`，不是重装。**

```python
import sys
print(sys.executable)
```

另外那条目录叫 `3.13.12`，里面装的其实是 `3.13.14`——**路径名不能当版本用**。

### 2. PyCharm 新建项目 = 独立 venv，空环境

`.venv` 里只有一个裸 Python，什么都没装。这不是故障，是标准做法（每个项目库版本隔离）。

**结论：保留 venv，往里装，不要退回全局。** 装包命令：

```bash
python -m pip install pandas pymysql sqlalchemy openpyxl -i https://pypi.tuna.tsinghua.edu.cn/simple
```

两个细节：
- 用 `python -m pip` 而不用裸 `pip`——保证装进当前解释器，不会装到别处
- `-i` 后跟清华镜像，国内快十倍

### 3. 终端 ≠ Python 控制台（两者混了半小时）

| 提示符 | 在哪 | 能敲什么 |
|---|---|---|
| `>>>` 或 `File "<python-input-0>"` | Python 控制台 | 只有 Python 代码 |
| `(.venv) PS D:\...>` | 终端 Terminal | `pip`、`git`、`dir`、`python` 等系统命令 |

把 `python -m pip install ...` 粘进 `>>>` 后面，Python 会把 `python` 当变量、`-m` 当减号，报 `SyntaxError`。

终端快捷键：`Alt + F12`（或 `视图 → 工具窗口 → 终端`）。

### 4. 数据库连接串写错了却"能跑"

```python
# 错（多写了 // 和 /）
"mysql+pymysql://root:@//127.0.0.1/:3306/practice?charset=utf8mb4"
# 对
"mysql+pymysql://root:@127.0.0.1:3306/practice?charset=utf8mb4"
```

格式只有一套：`协议://用户:密码@主机:端口/库名?参数`

**能跑是因为解析器容错，不是因为它对。** 换版本换机器立刻崩。这种"能跑但是错的"代码最危险，因为它不会给你任何提示。

### 5. `.gitignore` 缺失

`data-job` 仓库之前没有 `.gitignore`，`.venv` 一旦生成就是几千个文件。已补：

```
.venv/  venv/  __pycache__/  *.py[cod]  .idea/  *.iml  .ipynb_checkpoints/
```

### 6. PyCharm 自带数据库工具，不用装 DataGrip

`+ → 数据源 → MySQL`，填主机 `127.0.0.1` / 端口 `3306` / 用户 `root` / 密码留空 / 库 `practice`，然后点**下载缺失的驱动程序**。

已知三个坑：
- `server time zone unrecognized` → 高级标签设 `serverTimezone=Asia/Shanghai`
- `Public Key Retrieval is not allowed` → 高级标签设 `allowPublicKeyRetrieval=true`
- 驱动下载卡住 → 网络问题，等或换离线方案

---

## 二、pandas 到底是个什么定位

### 抽象层级光谱

```
纯 Python（自己写 for）  →  pandas（整列向量化）  →  SQL（只写要什么）
     自由，但慢                  灵活，吃内存              快，但是黑盒
```

- **语法层**：pandas 就是 Python 语法，没有新语言。
- **思维层**：pandas 离 Python 远、离 SQL 近。写 pandas 有 90% 时间在做 SQL 的那些事（筛选、分组、聚合、连接、排序、开窗），只是换了语法。
- **真正的差别**：SQL 声明式（引擎决定怎么算），pandas 命令式（**你自己决定执行顺序**）。写 pandas 等于自己写执行计划。

### SQL → pandas 映射表

| SQL | pandas |
|---|---|
| `select a, b` | `df[['a', 'b']]` |
| `where` | `df[df['a'] > 1]` |
| `group by` + 聚合 | `df.groupby('a').agg(...)` |
| `having` | `.filter(lambda g: len(g) > 10)` |
| `order by` | `.sort_values('a', ascending=False)` |
| `join` | `.merge()` |
| 窗口函数 | `.transform()` / `.rolling()` / `.shift()` |

### 纠正一个错说法："pandas 小而快"

不成立。**pandas 快的原因是循环下沉到了 C 层（numpy），不是因为小。** 代价是数据必须全量装进内存，超了就崩，没有中间态。

真实边界：**几十万到几百万行 pandas 更爽；上千万行回 SQL 或 Spark。** "小"是硬限制，不是优点。

---

## 三、numpy 为什么是"发动机"

一句话：**内存连续 + 类型统一 + 循环在 C 里跑。**

### 1. 内存连续（影响最大，最常被忽略）

同样 5 个数：

- **list**：1 个指针数组 + 5 个散落在堆上的独立对象 = **6 块内存**，每块带引用计数和类型头
- **ndarray**：1 块连续内存，5 × 8 = 40 字节，纯裸数据

CPU 一次读一条缓存行（64 字节）：ndarray 读第 1 个数时第 2~8 个已经进 L1 了；list 每次都可能 cache miss，回主存取。

这和 SQL 索引优化是同一个道理：**连续访问快，随机访问慢。**

### 2. 类型统一，CPU 才能批量算

`dtype` 一致 → 一条向量指令（SIMD/AVX）一次算 4~8 个数。list 里什么都能装，CPU 必须逐个判类型，向量指令用不上。

### 3. 循环不在解释器里

`df['x'] * 2` 是"把整块内存交给 C"，一次解释器开销都没有。纯 Python 的 `for x in lst: total += x` 每轮都要走字节码分发 + 引用计数 + 创建新对象。

数量级参考：1000 万整数求和，纯 Python 约 0.5 s，numpy 约 0.01 s，**差 50 倍**；但 numpy 的峰值内存是固定的一大块，纯 Python 是几百万个小对象堆出来的。

### 代价（必须一起记）

1. **类型必须统一**。混了字符串/None，`dtype` 退化成 `object`，**立刻掉进慢速路径**，比 list 还慢。
2. **必须全量进内存**，没有落盘 spill。
3. **单元素操作比纯 Python 还慢**（要把裸数据包装成 Python 对象再算）。快只在批量。
4. **在 ndarray 上写 `for` 循环，优势全灭**——最常见的新手错误，正确做法是 `a * 2`。

### 和 pandas 的关系

**pandas 的 Series 底层就是一个 numpy 数组 + 一个 index 数组。** 快是 numpy 快，爆内存也是 numpy 爆。pandas 没有自己的引擎，它是套在 numpy 外面的"带列名的皮"。

推论：`df.iterrows()` 极慢，因为它把连续的 ndarray 拆成了一个个 Python 对象。

---

## 四、三个核心对象

| 对象 | 是什么 | 维度 |
|---|---|---|
| **DataFrame** | 一张带行号索引的二维表 | 二维 |
| **Series** | 单独一列 | 一维 |
| **index** | 行标签，pandas 自己加的 | 不是数据 |

**DataFrame 是 Series 的容器，Series 是能整体计算的一列。**

### 单方括号 vs 双方括号（最经典的坑）

| 写法 | 结果 | 规则 |
|---|---|---|
| `df["event"]` | **Series** | 方括号里装**字符串** → 降维 |
| `df[["event"]]` | **DataFrame** | 方括号里装**列表** → 保维 |

记忆：**装列表就保维，装字符串就降维。**

延伸：取多列必须写 `df[["a", "b"]]`。写成 `df["a", "b"]` 会被当成一个元组去匹配列名，报 `KeyError`。

---

## 五、四个探查命令（拿到任何新表，无脑跑这四行）

| 命令 | 回答什么 | 等价 SQL |
|---|---|---|
| `df.head()` | 长什么样 | `select * limit 5` |
| `df.shape` | 多大，`(行, 列)` | 行数 + 列数 |
| `df.dtypes` | 每列什么类型 | `desc 表` 的一部分 |
| `df["col"].value_counts()` | 每个取值各多少条 | `select col, count(*) group by col order by 2 desc` |

补充第五个：`df.describe()` 看数值列的 min / max / 分位数，用来发现脏数据。

### 属性 vs 方法（最容易踩）

- **带括号 = 方法**，调用一次算一遍
- **不带括号 = 属性**，直接读

| 属性 | 方法 |
|---|---|
| `shape` `dtypes` `columns` `index` `size` | `head()` `tail()` `value_counts()` `describe()` `sort_values()` |

`df.shape()` 会报 `'tuple' object is not callable`——元组是数据，不是函数。

### 今天真实的报错案例

我给的代码里写了 `df["event_type"]`，实际列名是 `event`，报 `KeyError`。

但答案早就在屏幕上：`(19, 3)` 说明只有 3 列，`dtypes` 把三个列名都打出来了。

**教训：报错发生之前，输出里通常已经有全部线索。读输出比读报错重要。**

固定动作：写任何 pandas 代码前先 `print(df.columns)`，不要凭记忆写列名。

---

## 六、groupby 方法链

### 每一环的返回类型

```
df                                  → DataFrame
.groupby("user_id")                 → DataFrameGroupBy（不是表！是"还没执行的计划"）
.size()                             → Series
.sort_values(ascending=False)       → Series
.head(5)                            → Series
```

**核心规则：上一步的返回类型，决定下一步能用哪些方法。**

`df.groupby("user_id").sort_values(...)` 会报 `AttributeError`——分组器没有这个方法，因为结果还没算出来。

一句话记法：**groupby 是计划，不是结果。先 `size()` / `count()` / `agg()` 执行，才拿到数据。**

### size vs count

| 方法 | 返回 | 数的是 | 等价 SQL |
|---|---|---|---|
| `.size()` | Series | **行数**（空值也算） | `count(*)` |
| `.count()` | DataFrame | **每列的非空值个数** | `count(某列)` |

`.count()` 输出几列 = 表里有几个数据列，和"你想统计什么"无关。

### 分组键会变成索引

`groupby("user_id")` 之后，`user_id` 被挪到索引位置，不再是列。这是 pandas 和 SQL 最大的习惯差异——SQL 的 `group by` 结果里分组键还在一列。

要还原：`c.reset_index()`。这个动作以后天天用。

---

## 七、今天最值钱的一课：排序与对齐

### 事件复盘

`size()` 输出 `5, 4, 3, 2, 2`，`count()` 输出 `4, 2, 3, 2, 2`，看起来对不上，于是怀疑数据有空值。

真相：**数据零空值。** 两个输出对不上的原因是：

- `t = s.sort_values(...)` 把 `t` 的行序改成了 `7, 1, 3, 2, 4`
- `c = g.count()` 没排序，行序还是 `1, 2, 3, 4, 5`
- 然后按"第几行"去逐个对比 → **把不同的人放在一起比**

第一位的 5 是 `user_id=7` 的，4 是 `user_id=1` 的。五行里只有第三行恰好都是 `user_id=3`，所以只有它看起来对得上。

### 我犯的两个错（比结论更重要）

1. **循环论证**：看到 `count` 给 4，就断言"行数也是 4"，用结论证明结论。行数只能从 `size()` 或 `shape` 得到。
2. **采信未经核对的数据**：没有核对那 5 个数字对应哪些 user_id，就编出了"缺 1 个、缺 2 个空值"的差异表。

讽刺的是：一直在强调"读输出先看索引"，自己却只看数字不看标签。

### 机制（一句话）

> **两个输出要对比，必须按行标签（`user_id`）对齐；按位置对齐，只要任何一边排过序，就全错，而且不报错。**

`head(5)` 无罪——如果两边都排过序，`head(5)` 截出来完全一致。**有罪的是"按位置对比"这个动作。**

这个坑在 `merge` 上会放大成灾难：两个表按索引对齐，一旦对错，算出来的数全错，**且静默**。静默错误比报错可怕得多。

### 和 SQL 老毛病的联系

漏 `order by`（今天第 7 次）和这次错位，是同一个根源的两面：**没有把"顺序"当成结果的一部分。**
漏排序 → 顺序不确定；多了排序没对齐 → 对比错位。

---

## 八、遗留问题

| 问题 | 状态 |
|---|---|
| `date_format` 用法 | 错，待补 |
| `DATE` 减数字变成 YYYYMMDD 八位整数（`20261101-3=20261098`） | 错，待补 |
| `timestampdiff` "数整块 + 向零截断"语义 | 错，待补 |
| 时间函数 8 连 | 4/8 |
| 漏 `order by` | **第 7 次**，已定硬规矩：写完带 `group by` 的 SQL 必查一遍 |
| "抽象正确、具体为空" | 第 4 题先答"要认识源数据"，被追问才落到机制。**说机制，别说态度** |

时间函数四个错点的实测值（照抄下来背）：

- `20261101 - 3 = 20261098`（不是 20261031）
- `avg(event_date) = 20160302`（DATE 进算术变成八位整数）
- `09:00 → 09:30:59`，`timestampdiff(minute)` 返回 **30**（向零截断）
- `00:10 → 23:50`，`timestampdiff(hour)` 返回 **23**
- `1/31 → 3/1`，`timestampdiff(month)` 返回 **1**
- `23:00 → 次日 01:00`，`timestampdiff(day)` 返回 **0**

---

## 九、明天

1. **9:30 起，40 分钟**：把时间函数四个错点手写验证一遍，不许只看。
2. **pandas 重写漏斗第一步**：`pivot_table` 行转列，把 `user_id × event` 的宽表做出来。
3. 然后 `groupby().cumsum()`、`shift()`、`nunique()`——用 pandas 把 SQL 写过的漏斗重走一遍，两套工具对照着学。

---

## 附：今天跑通的完整代码

```python
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("mysql+pymysql://root:@127.0.0.1:3306/practice?charset=utf8mb4")
df = pd.read_sql("select * from user_event", engine)

print(df.columns)
print(df.head())
print(df.shape)
print(df.dtypes)
print(df["event"].value_counts())

s = df.groupby("user_id").size().sort_values(ascending=False)
print(s.head(5))

print(df.isna().sum())
```
