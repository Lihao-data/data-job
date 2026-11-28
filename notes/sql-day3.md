# Day 3 · 日期函数、留存率、文本函数

> 2026-11-28 · 牛客 SQL 第 31–35 题

---

## 一、次日留存率：日期偏移对齐（今天最重要的一题）

### 需求

「用户在某天答题，第二天也来答题」的比例。

### 我的解法

```sql
SELECT AVG(IF(b.device_id IS NOT NULL, 1, 0)) AS avg_ret
FROM (SELECT DISTINCT device_id, `date`
      FROM question_practice_detail) a
LEFT JOIN (SELECT DISTINCT device_id, DATE_SUB(`date`, INTERVAL 1 DAY) AS `date`
           FROM question_practice_detail) b
       ON a.`date` = b.`date` AND a.device_id = b.device_id;
```

### 为什么对：B 表减一天

```text
原始：用户1 在 8/13、8/14 各答一次

A（原样）        B（每个日期 -1 天）
1 | 8/13         1 | 8/12
1 | 8/14         1 | 8/13   ← 来自原始的 8/14

JOIN 后：
a(1,8/13) 匹配 b(1,8/13)  → 该用户 8/13 和 8/14 都来过，算 1
a(1,8/14) 无匹配          → 最后一天没有次日，算 0
```

**核心：B 表减一天 = 把「第二天的记录」伪装成「第一天的记录」，这样同一天就能对上。**

### 三个关键件

| 部件 | 作用 | 漏了会怎样 |
|---|---|---|
| `LEFT JOIN` | 没在次日出现的人必须留下 | 用 `INNER` 则这批人从分母消失，留存率永远 100% |
| `DISTINCT` | 一人一天只算一次 | 活跃用户占多行，AVG 被拉偏 |
| `AVG(IF(cond,1,0))` | 把「有没有」变成 0/1 再求比例 | — |

### 等价写法

```sql
-- 换一种：A 加一天，B 不动
ON b.`date` = DATE_ADD(a.`date`, INTERVAL 1 DAY)
```

两者完全等价。把变换放在子查询里，JOIN 条件更干净。

> **这是通用技巧：日期偏移对齐（self-join with offset）。** 留存、复购、连续登录、用户回访全都用它。特征是——不需要 `DATEDIFF`，只需要一张表错开时间跟自己对上。

### 我的自评（保留）

> 「对 join 的认识还不够，不太会用这个。」

**判断准确。** 原因不是不懂语法，是见过的「用 JOIN 解决什么问题」的场景太少。

JOIN 的本质：**按某个条件把两个集合配对**。剩下全是判断题：

| 问题 | 决定 |
|---|---|
| 左表的行要不要全留？ | 要 → `LEFT`；不要 → `INNER` |
| 配不上的行怎么办？ | 补 NULL，再用 `IF(... IS NOT NULL)` 判断 |
| 拿什么当配对条件？ | 业务上的「同一个人」「同一天」「同一笔订单」 |

**只能靠题量补，不能靠看。**

---

## 二、日期函数

### 取某一部分

```sql
YEAR(d)  MONTH(d)  DAY(d)         -- 2026 / 11 / 28
HOUR(t)  MINUTE(t)  SECOND(t)
QUARTER(d)                         -- 季度
DAYOFWEEK(d)                       -- 1=周日 … 7=周六（MySQL）
LAST_DAY(d)                        -- 当月最后一天
DATE(d)                            -- 只留日期部分
EXTRACT(YEAR FROM d)               -- 标准 SQL 写法
```

### 加减：必须带单位

```sql
DATE_ADD(d, INTERVAL 1 DAY)        -- ✅
DATE_SUB(d, INTERVAL 7 DAY)        -- ✅
d + INTERVAL 1 MONTH               -- ✅ 月末自动处理（1/31 + 1月 = 2/28）

d + 1                               -- ❌ 当整数加！
```

| 表达式 | 结果 | 说明 |
|---|---|---|
| `'2026-11-28' + 1` | `20261129` | 巧合对了（不进位） |
| `'2026-11-30' + 1` | `20261131` | **不存在的日期** |
| `'2026-12-31' + 1` | `20261232` | **完全不是 2027-01-01** |
| `'2026-12-01' - '2026-11-30'` | `71` | **实际只差 1 天** |

**原因：MySQL 把日期串隐式转成数字 `20261128`，然后做整数运算。不报错，结果全错。**

### 日期差

```sql
DATEDIFF(d1, d2)                   -- = d1 - d2，只算日期部分
TIMESTAMPDIFF(DAY, d1, d2)         -- 更灵活，可换 MONTH / YEAR / HOUR
```

**`DATEDIFF` 忽略时分秒**：`DATEDIFF('2026-11-28 23:59', '2026-11-28 00:01')` 返回 0。

### 格式化

```sql
DATE_FORMAT(d, '%Y-%m-%d')         -- 2026-11-28
DATE_FORMAT(d, '%Y-%m')            -- 按月分组常用
STR_TO_DATE('2026-11-28', '%Y-%m-%d')   -- 字符串 → 日期
```

`%i` 是**分钟**，`%m` 是**月份**，最容易混。

### 索引坑

```sql
WHERE YEAR(order_date) = 2026                    -- ❌ 全表扫描
WHERE order_date >= '2026-01-01'
  AND order_date <  '2027-01-01'                 -- ✅ 走索引
```

**函数套在「常量」上，不要套在「列」上。**

---

## 三、文本函数

### 按位置截取

```sql
SUBSTRING(str, 起始位置, 长度)     -- 位置从 1 开始！不是 0
LEFT(str, n)    RIGHT(str, n)
```

### 按分隔符截取（重点）

```sql
SUBSTRING_INDEX(str, 分隔符, n)
    n > 0  → 从左边数，第 n 个分隔符「之前」的部分
    n < 0  → 从右边数，第 |n| 个分隔符「之后」的部分
```

以 `'180cm,75kg,27,male'` 为例：

| 写法 | 结果 |
|---|---|
| `SUBSTRING_INDEX(s, ',', 1)` | `180cm` |
| `SUBSTRING_INDEX(s, ',', 2)` | `180cm,75kg` |
| `SUBSTRING_INDEX(s, ',', -1)` | `male` |
| `SUBSTRING_INDEX(s, ',', -2)` | `27,male` |

**注意：`n` 是「个数」，不是「第几个」。** 正数给你「前 n 段拼起来」，负数给你「后 n 段拼起来」。

### 取中间任意第 n 段：嵌套两次

```sql
SUBSTRING_INDEX(SUBSTRING_INDEX(str, ',', n), ',', -1)
```

```text
'180cm,75kg,27,male'
   ↓ SUBSTRING_INDEX(s, ',', 3)
'180cm,75kg,27'
   ↓ SUBSTRING_INDEX(..., ',', -1)
'27'
```

**思路：先用正数切到「第 n 段结束」，这时它变成最后一段，再用 -1 取走。**

### 配套

```sql
LOCATE('x', str)          -- 返回位置，找不到返回 0
CHAR_LENGTH(str)          -- 字符数（中文 = 1）
LENGTH(str)               -- 字节数（中文 = 3）！！算长度用 CHAR_LENGTH
CONCAT(a, b)    REPLACE(str,'a','b')    TRIM(str)
```

### 动手前先查数据

```sql
-- 每行有几个逗号：LENGTH(原串) - LENGTH(去掉逗号的串)
SELECT DISTINCT LENGTH(profile) - LENGTH(REPLACE(profile, ',', '')) AS comma_cnt
FROM user_submit;
```

结果只有 3 → 格式统一；出现 2 或 4 → 数据不规整，位置会错。

> 这招也通用：**算某个字符出现几次，就用「原长度 - 删掉该字符后的长度」**。

---

## 四、派生表（子查询当表用）

```sql
SELECT ... FROM (SELECT device_id, `date` FROM t) AS a    -- 别名必须写
```

**报错 `Every derived table must have its own alias` 就是漏了别名。**

原因：子查询是个匿名结果集，没有名字外层就无法用 `a.xxx` 指称它。表本身有表名，所以能省。

---

## 五、IF / CASE：把判断变成可计算的数字

```sql
IF(条件, 成立时给什么, 不成立时给什么)      -- MySQL 独有，是函数不是语句
CASE WHEN 条件 THEN ... ELSE ... END        -- 标准 SQL，推荐
```

### 核心用法：转成 0/1 再聚合

```sql
SUM(IF(cond, 1, 0))     -- 满足条件的「数量」
AVG(IF(cond, 1, 0))     -- 满足条件的「比例」
```

**文字不能求平均，数字才能。这一步是所有比率类指标的前提。**

| 指标 | 写法 |
|---|---|
| 留存率 | `AVG(IF(次日有记录, 1, 0))` |
| 转化率 | `AVG(IF(下单了, 1, 0))` |
| 点击率 | `SUM(点击) / SUM(曝光)` |
| 合格率 | `AVG(IF(score >= 60, 1, 0))` |

### SQL 没有「if 语句」

- `IF ... THEN ... END IF` 是**语句**，只能写在存储过程里
- `IF(a,b,c)` 是**函数**，返回一个值，能用在查询里

**根因：SQL 是声明式的，没有「执行到第几行」的概念，所以不存在条件跳转。**

从 Python 过来要做的翻译：

| Python 思维 | SQL 工具 |
|---|---|
| 「如果满足条件，就把他计入」 | `IF(cond,1,0)` 再 `SUM`/`AVG` |
| 「只处理满足条件的行」 | `WHERE` |
| 「只保留满足条件的组」 | `HAVING` |

---

## 六、今天踩的坑

| # | 错误 | 教训 |
|---|---|---|
| 1 | `HAVING day(date) AND day(...)` | `DAY()` 返回 1–31，非 0 即真，**条件永远成立，等于没写** |
| 2 | 用 `HAVING` 判断「某天有没有记录」 | `HAVING` 筛的是组，不是行。**判断存在性要用 JOIN / IN / EXISTS** |
| 3 | `SELECT date` + `GROUP BY device_id` | 非聚合列不在 GROUP BY 里，组内有多值，无法确定取哪个 |
| 4 | 以为 `SELECT` 会返回组内所有值 | **GROUP BY 是「合并」不是「打包」**，一格只能放一个值。要拼接用 `GROUP_CONCAT` |
| 5 | 派生表漏别名 | 子查询没有名字，外层无法指称 |
| 6 | `GROUP_CONCAT` 后用 `LIKE '%8-14%'` 判留存 | 能跑但错、慢、会误匹配，**会被面试官当场否掉** |

---

## 七、待学

- [ ] 窗口函数 `ROW_NUMBER` / `RANK` / `SUM() OVER()` —— 占面试 20%
- [ ] CTE（`WITH`）—— 比多层派生表清楚
- [ ] 连续登录 N 天（日期偏移 + 分组间隙法）
- [ ] 漏斗分析
- [ ] 行转列 / 列转行
