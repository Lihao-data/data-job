# Day 4 · 窗口函数、取整行、索引失效

> 2026-11-29 · 牛客 36–39（40 为 REGEXP 题，跳过）· LeetCode 175 / 182 / 183 / 596 / 620 / 178 / 184 / 185

---

## 〇、今天补上了 Day 3 的欠账

Day 3 的「待学」第一条写着：

> 窗口函数 `ROW_NUMBER` / `RANK` / `SUM() OVER()` —— 占面试 20%

今天补完了。**这是数据开发岗面试出现频率最高的一个语法点**，比 JOIN 还高频，因为 JOIN 人人会，窗口函数能筛掉一半人。

---

## 一、窗口函数：不合并行，只加一列

### 一句话定义

**在保留每一行的前提下，给每行多算一列，算的时候参考它所在组的其他行。**

### 和 GROUP BY 的根本区别

| | GROUP BY | 窗口函数 |
|---|---|---|
| 行数 | **变少**（5 行 → 2 行） | **不变**（5 行还是 5 行） |
| 结果 | 只剩聚合值和分组列 | 原样保留所有列，**多出一列** |
| 典型用途 | 汇总报表 | 算排名、占比、累计 |

### 语法骨架

```sql
函数名() OVER ( PARTITION BY 分组列  ORDER BY 排序列 )
```

- `PARTITION BY` = 分组，但**不合并**，只是给每行贴上「你属于哪一组」
- `ORDER BY` = 组内排序，决定「算到当前行时，看到的是哪一段」

### 三个必记的函数组

| 类别 | 函数 | 用途 |
|---|---|---|
| 排名 | `ROW_NUMBER()` `RANK()` `DENSE_RANK()` | 组内第几名 |
| 聚合 | `SUM/AVG/COUNT/MAX/MIN() OVER` | 累计、组内总和、组内平均 |
| 移位 | `LAG()` `LEAD()` | 上一行、下一行（环比、同比） |

**聚合函数全都能当窗口函数用**，加个 `OVER()` 就行，不用换函数名。

### 最容易错：ORDER BY 加不加，语义完全不同

```sql
SUM(salary) OVER (PARTITION BY dept)                  -- 整组总和，每行都一样
SUM(salary) OVER (PARTITION BY dept ORDER BY salary)  -- 累计到当前行
```

**少了 `ORDER BY` 就是总和，加了就是累计。** 一字之差，结果全变。

### 占比：窗口函数不可替代的场景

```sql
SELECT dept, name, salary,
       SUM(salary) OVER (PARTITION BY dept) AS dept_total,
       ROUND(salary / SUM(salary) OVER (PARTITION BY dept) * 100, 2) AS pct
FROM emp;
```

GROUP BY 只能给 2 行汇总，而「每人占总薪资多少」必须在 5 行的粒度上算。
以前的做法是 GROUP BY 算一次再 JOIN 回原表，现在一行解决。

---

## 二、三个排名函数：区别只在并列

用 100、100、90、90、80 测：

| 函数 | 结果 | 并列 | 跳号 |
|---|---|---|---|
| `ROW_NUMBER()` | 1, 2, 3, 4, 5 | 强制不并列 | — |
| `RANK()` | 1, 1, 3, 3, 5 | 并列 | **跳号** |
| `DENSE_RANK()` | 1, 1, 2, 2, 3 | 并列 | **不跳号** |

### 怎么选：看题目问的是「人」还是「档」

以「部门薪资前 3」为例，部门薪资是 100、90、90、80：

| 函数 | 排名 | `<= 3` 返回几个人 |
|---|---|---|
| `RANK` | 1, 2, 2, **4** | 3 人（80 被排除） |
| `DENSE_RANK` | 1, 2, 2, **3** | 4 人（80 也算第三档） |

- 题目说「薪资前三**档**」→ `DENSE_RANK`
- 题目说「**3 个**员工」→ `ROW_NUMBER`
- 只要有并列且题目没说怎么办 → 先去读题面，别猜

**LeetCode 185 官方用 `DENSE_RANK`。** 我第一次用了 `RANK`，测试数据没并列所以过了，但数据一换就错。

> **这种错最难查：不报错、能通过测试、只在真实数据上出错。**

---

## 三、取「最大值那一整行」：两条完全不同的路线

### 路线 A：窗口函数（求位置）

```sql
SELECT Department, Employee, Salary
FROM (
    SELECT d.name AS Department, e.name AS Employee, e.salary AS Salary,
           DENSE_RANK() OVER (PARTITION BY e.departmentId ORDER BY e.salary DESC) AS rn
    FROM Employee e JOIN Department d ON e.departmentId = d.id
) t
WHERE rn = 1;
```

→ 先算「每个人在部门里排第几」，再筛第 1 名。**求的是位置。**

### 路线 B：聚合 + 双条件 JOIN（求标准）

```sql
SELECT d.name AS Department, e.name AS Employee, e.salary AS Salary
FROM Employee e
JOIN Department d ON e.departmentId = d.id
JOIN (
    SELECT departmentId, MAX(salary) AS max_s
    FROM Employee GROUP BY departmentId
) t ON e.departmentId = t.departmentId AND e.salary = t.max_s;
```

→ 先算「每个部门的最高值是多少」，再找「谁等于这个值」。**求的是数值。**

**注意路线 B 里根本没有 `rank`。** 这是判断「换没换解法」的硬标准：

> **把 `rank()` 那行删掉，逻辑还成立吗？**
> 成立 → 聚合路线；报错 → 窗口函数路线。

### 两条路线怎么选

| | 聚合路线（MAX） | 窗口函数路线（RANK） |
|---|---|---|
| 取第 1 名 | 干净利落 | 要包一层 |
| 取第 2 名 | **做不到** | `rn = 2` |
| 取前 N 名 | **做不到** | `rn <= N` |
| 并列处理 | 自动包含所有并列者 | 自动包含所有并列者 |
| 性能 | 扫一遍比大小，**不排序** | 必须排序，可能落盘 |

**性能这条要记住：`RANK()` 的 `ORDER BY` 是真在排。** 几百万行的表跑排名，MySQL 内存不够会写临时文件到磁盘，SQL 卡二十分钟就是它干的。

**结论：只要第一名，用聚合；要第 N 名或前 N 名，只能用窗口函数。**

### 关键易混点：子查询不是一种「解法」

```sql
-- 这也用了子查询，但它属于窗口函数路线
FROM ( SELECT ..., RANK() OVER (...) AS rn FROM Employee ) t WHERE rn = 1
```

**子查询在这里只是容器，不承担逻辑。** 真正的逻辑在 `RANK` 那一行。判断路线看核心那一行，不看有没有子查询。

---

## 四、NULL：三值逻辑（今天第二个重点）

### `= NULL` 永远不成立

```sql
WHERE b.id = NULL      -- ❌ 返回 0 行
WHERE b.id IS NULL     -- ✅
```

**NULL 不是「空」，是「不知道」。** `b.id = NULL` 的意思是「b.id 等于一个我不知道的值」——结果还是不知道，被 WHERE 过滤掉。

所以：

| 表达式 | 结果 |
|---|---|
| `b.id = NULL` | 0 行 |
| `b.id != NULL` | **也是 0 行** |
| `NULL = NULL` | **还是不成立** |

**两个方向都是 0 行**，这才是关键：NULL 不能用 `=`、`!=`、`<`、`>` 比较，只能 `IS NULL` / `IS NOT NULL`。

### 「从不做某事」的两种写法

```sql
-- 写法 A：LEFT JOIN 找补 NULL 的行（推荐）
FROM Customers c
LEFT JOIN Orders o ON c.id = o.customerId
WHERE o.id IS NULL

-- 写法 B：NOT IN（有风险）
WHERE c.id NOT IN (SELECT customerId FROM Orders)
```

**写法 B 的致命缺陷**：如果 `Orders.customerId` 里含一个 NULL，`NOT IN` 会**整个失效**，返回 0 行。因为 `x NOT IN (1, 2, NULL)` 等价于 `x != 1 AND x != 2 AND x != NULL`，最后一项是 UNKNOWN，整个条件不成立。

> **别用 `NOT IN` 查可能含 NULL 的列。** 用 `LEFT JOIN ... IS NULL` 或 `NOT EXISTS`。

### NULL 在其他地方的表现

| 写法 | 行为 |
|---|---|
| `COUNT(*)` | 数所有行，**包括 NULL 行** |
| `COUNT(列)` | **忽略 NULL** |
| `SUM/AVG/MAX/MIN(列)` | 忽略 NULL（全 NULL 才返回 NULL） |
| `IF(NULL, a, b)` | 走 `b` 分支（UNKNOWN 当假处理） |
| `NULL + 1` | NULL |

---

## 五、索引失效：为什么不能在列上套函数

### 索引是什么

`date` 列上的索引是一个 **B+ 树**，叶子节点按 `date` 的原始值从小到大排好，持久化在磁盘上。**它不存 `MONTH(date)` 的结果。**

### 为什么有序就快

100 万行，B+ 树高约 3 层，查一条只读 3 个磁盘页。因为它有序，可以二分：从中间比较，决定往左还是往右，每次砍一半。

没有索引，就只能从第一页翻到最后一页。

### 套函数之后发生了什么

```sql
WHERE MONTH(date) = 8
```

索引里排好的是 `date`，而你要找的是「月份为 8」的行——**索引里没有月份的排序，二分无从下手**。

数据库只剩一条路：**把每一行的 `date` 取出来，算一次 `MONTH()`，再判断是不是 8。** 一百万行算一百万次。

**核心不是「算这一百万次太慢」，是「算出来的结果没排序」。** 参数化一下就明白了：

```text
date（索引有序）      MONTH(date)
2020-12-20     →        12
2021-01-05     →         1     ← 顺序断了
2021-08-01     →         8
2021-09-03     →         9
```

`12` 后面是 `1`，升序断了，二分查找失去前提。

**这也解释了 `MONTH(date)=8` 为什么不分年**：`MONTH` 跨年不单调，和索引失效是同一个根源。

### 判断口诀

> **等号左边不能有函数。列必须裸着，才能用索引。**

| 写法 | 走索引 | 原因 |
|---|---|---|
| `date >= '2021-08-01'` | ✅ | 列裸着，范围 |
| `MONTH(date) = 8` | ❌ | 列被函数包裹 |
| `YEAR(date) = 2021` | ❌ | 同上 |
| `LIKE 'abc%'` | ✅ | 前缀确定，能二分 |
| `LIKE '%abc'` | ❌ | 开头未知，只能逐个看 |
| `UPPER(name) = 'ABC'` | ❌ | 列被函数包裹 |
| `id + 1 = 100` | ❌ | 列在表达式里 |
| `id = 99` | ✅ | 干净等值 |

### 一句话记住

> **索引解决的是「数据在哪儿」，不是「数据是多少」。**
> 你对列套了函数，等于改了「是多少」，那「在哪儿」就帮不上忙了。

### 自己验证：EXPLAIN

```sql
EXPLAIN SELECT * FROM t WHERE MONTH(date) = 8;
EXPLAIN SELECT * FROM t WHERE date >= '2021-08-01';
```

看两个字段：`type` = `ALL` 是全表扫描，`range`/`ref` 是走索引；`key` 为空说明没用上索引。

**别信教程，信 EXPLAIN。** 面试问「你怎么确认这条 SQL 没问题」，答案就是这个。

### 索引不是免费的

每插入/更新一行，索引都要跟着重排，还额外占磁盘。所以真实项目里索引是挑着建的。

**数仓里的常见解法不是硬套函数，而是冗余一列**（多存一个 `month` 字段或做日期分区），用空间换掉函数。

### 补充：函数索引

```sql
CREATE INDEX idx_m ON t ((MONTH(date)));
```

MySQL 8.0.13+ 支持，建完 `MONTH(date)=8` 也能走索引。但查询写法必须完全一致才能命中，维护成本高，**能用范围就先用范围**。

---

## 六、日期范围：为什么是 `< 下个月1号`

```sql
WHERE date >= '2021-08-01' AND date < '2021-09-01'    -- ✅
WHERE date >= '2021-08-01' AND date <= '2021-08-31'   -- ⚠️ 有坑
```

`date` 如果带时间部分（`2021-08-31 14:30:00`），`<= '2021-08-31'` 会被当成 `<= '2021-08-31 00:00:00'`，**漏掉当天的所有数据**。

**固定写法：`>= 本月1号 AND < 下月1号`。** 不用算月末是哪天，也不会漏。

---

## 七、结果集没有顺序（今天最反直觉的一条）

```python
l = [3, 1, 2]
for x in l: print(x)     # 永远 3, 1, 2，顺序是数据的一部分
```

```sql
SELECT * FROM t;         -- 顺序？数据库不回答这个问题
```

**表是集合（多重集），顺序不是数据的一部分。** 不写 `ORDER BY`，返回顺序取决于执行计划、索引、JOIN 算法、数据页物理分布、MySQL 版本——全都会变，且不通知你。

### 特别容易混的一对

```sql
RANK() OVER (PARTITION BY dept ORDER BY salary DESC)
```

这个 `ORDER BY` **只决定排名怎么算，不决定结果怎么排**。它是窗口函数内部为了算名次做的排序，算完就丢。

想让结果按部门、薪资排序，必须在外层**再写一个** `ORDER BY`：

```sql
FROM (...) t WHERE rn <= 3
ORDER BY Department, Salary DESC
```

**两个 ORDER BY，两个作用，互不相干。**

### 铁律

> **需要顺序，就必须写 `ORDER BY`。永远不要依赖「上次跑出来是这个顺序」。**

真实事故：测试环境数据量小、顺序看着对，上线后数据量大了、执行计划变了、顺序全乱。**不报错，只是默默地错。**

---

## 八、其他零碎

### COUNT(DISTINCT)：JOIN 放大行数时必需

一个用户做 5 道题，JOIN 后这个 `device_id` 变成 5 行：

```sql
COUNT(b.device_id)           -- 5，数的是「行」
COUNT(DISTINCT b.device_id)  -- 1，数的是「人」
```

三个坑：
1. `COUNT(DISTINCT *)` ❌ 不合法，DISTINCT 后面必须跟列
2. `SELECT DISTINCT COUNT(x)` ❌ 没用，DISTINCT 要写在括号**里面**
3. `COUNT(DISTINCT col)` 自动忽略 NULL

多列去重：`COUNT(DISTINCT dept, name)`（MySQL）。PostgreSQL 要 `COUNT(DISTINCT (dept, name))`。

### 取余

```sql
id % 2 = 1        -- 最常用，跨库通用性最好
MOD(id, 2) = 1    -- 函数形式
id MOD 2 = 1      -- 关键字形式
```

MySQL 负数取余符号跟被除数（`-5 % 3 = -2`）。Hive/Spark 用 `%` 或 `pmod()`，PostgreSQL 只有 `%`。

### 保留字撞车：`as rank` 报语法错误

`RANK` 在 MySQL 8.0 是**保留字**（窗口函数占用了这个词），不能直接当列别名：

```sql
as rank      -- ❌ ERROR 1064
as `rank`    -- ✅ 加反引号
```

同类：`desc`、`order`、`group`、`range`。**字段名撞关键字是新人最常见的报错来源之一。**

### 正则：今天判断为「暂时跳过」

```sql
WHERE name REGEXP '^张';                    -- 以「张」开头
WHERE phone REGEXP '^1[3-9][0-9]{9}$';      -- 手机号
```

`^` 开头、`$` 结尾、`.` 任意字符、`*` 零或多次、`+` 一或多次、`[0-9]` 字符集、`{2,4}` 重复次数。

**为什么不学：** LeetCode 数据库题库里几乎不出现，面试也不考。真正用得上是在项目里做日志解析、脏数据清洗。**而且 `REGEXP` 同样用不上索引**，和 `MONTH()` 一个道理。

---

## 九、今天踩的坑

| # | 错误 | 教训 |
|---|---|---|
| 1 | `b.id = null` | `= NULL` 永远不成立，两个方向都返回 0 行。用 `IS NULL` |
| 2 | `partition by b.name, order by ...` | **多一个逗号**，解析器期待列名却读到 `order`，报错指向 `order by` |
| 3 | `as rank` | `RANK` 是 MySQL 8.0 保留字，必须加反引号 |
| 4 | `partition by b.name` | 分区键用**名字**有风险，同名部门会合并。用 `departmentId` |
| 5 | 前后三档用了 `rank()` | 题的语义是「三档」不是「三人」，应用 `dense_rank()` |
| 6 | `month(c.date) = 8` | 不分年 + 索引失效。改成 `>= '2021-08-01' AND < '2021-09-01'` |
| 7 | `group by device_id` 漏了 `university` | SELECT 里的非聚合列必须全进 GROUP BY |
| 8 | 复旦那题套了一层多余子查询 | `COUNT(列)` 天生忽略 NULL，不需要 `if + sum` 再套一层 |
| 9 | 以为窗口函数的 `ORDER BY` 会决定输出顺序 | 它只管排名怎么算。输出顺序要外层另写 |

---

## 十、今日复盘（诚实版）

**做对的事**：后半段从「问概念」切到了「写代码」，178 / 184 / 185 三道都没有看题解先自己写。184 主动用了 `RANK()` 而不是 `ROW_NUMBER()`，这个判断比写对更有价值。

**问题**：今天问了 7 个概念（教程、窗口函数、MIN、索引、DISTINCT、正则、取余），实际交的代码 12 道。**比例不对。** 概念看再多也不会变成手上的能力，遇到不会的语法时**贴题目**比问「XX 是什么」有效十倍。

**方法上的收获**：语法报错时先写一行最小可复现语句——能跑通说明问题在自己后面加的语句里，跑不通说明是环境/版本问题。**二分法永远比肉眼扫描快。**

---

## 十一、待学（更新）

- [x] ~~窗口函数 `ROW_NUMBER` / `RANK` / `SUM() OVER()`~~ ← Day 4 完成
- [ ] 窗口函数帧 `ROWS BETWEEN ... AND ...` —— 滑动窗口，算「近 7 天」
- [ ] CTE（`WITH`）—— 比多层派生表清楚
- [ ] 连续登录 N 天（日期偏移 + 分组间隙法）
- [ ] 185 的第二版：为什么聚合路线做不到「前三」
- [ ] 漏斗分析
- [ ] 行转列 / 列转行
- [ ] `EXISTS` vs `IN` vs `JOIN` 的性能差异

---

## 附：今日题目清单

| 平台 | 题号 | 考点 | 结果 |
|---|---|---|---|
| 牛客 | 36–39 | 综合 | 完成 |
| 牛客 | 40 | REGEXP | **主动跳过**（判断正确） |
| LC | 175 | LEFT JOIN 保底 | 一次过 |
| LC | 182 | GROUP BY + HAVING | 一次过 |
| LC | 183 | LEFT JOIN IS NULL | `= NULL` 错一次 |
| LC | 596 | COUNT(DISTINCT) | 一次过 |
| LC | 620 | WHERE + ORDER BY + 取余 | 一次过 |
| LC | 178 | DENSE_RANK | 保留字撞车一次 |
| LC | 184 | 部门最高工资（两版） | 逗号错一次 |
| LC | 185 | 部门前三（DENSE_RANK） | `rank` 改 `dense_rank` 一次 |

**牛客后段需会员，平台已切至 LeetCode（leetcode.cn → 题库 → 数据库标签）。**
