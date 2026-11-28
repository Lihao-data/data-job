# Day 2 · SQL 进阶：JOIN、UNION、CASE WHEN

> 2026-11-28 · 牛客 SQL 第 1–30 题
> https://www.nowcoder.com/exam/oj?questionJobId=10&subTabName=online_coding_page

---

## 一、执行顺序：你写的顺序 ≠ 数据库跑的顺序

### 书写顺序（必须这么写，写错就报错）

```text
FROM / JOIN  →  WHERE  →  GROUP BY  →  HAVING  →  SELECT  →  ORDER BY  →  LIMIT
```

### 数据形态在每一步怎么变

```text
表  → 行  → 行  → 组  → 组  → 行  → 排好序的行  → 前 N 行
     WHERE  GROUP  HAVING  SELECT
```

**核心：WHERE 处理「行」，GROUP BY 把「行」变「组」，HAVING 处理「组」。**

### 由顺序推出的四条规则（这比背顺序有用）

| 规则 | 原因 |
|---|---|
| `WHERE` 不能用聚合函数 | 那时还没有「组」，`COUNT()` 无从算起 |
| `WHERE` 不能用 `SELECT` 的别名 | `SELECT` 还没执行，别名不存在 |
| `HAVING` 可以用聚合函数 | 它处理的就是组 |
| `ORDER BY` 可以用 `SELECT` 的别名 | 它在 `SELECT` 之后执行 |

> 报错看到 `near 'where'` / `near 'order by'`，**先查子句顺序，别先怀疑拼写。**

---

## 二、JOIN 的三条硬规则

### 规则 1：JOIN 之后，所有列都带前缀

```sql
-- ❌ 报错：Column 'device_id' in field list is ambiguous
SELECT device_id FROM user_profile
INNER JOIN question_practice_detail ON ...;

-- ✅ 表别名 + 列前缀
SELECT a.device_id, b.question_id, b.result
FROM user_profile a
INNER JOIN question_practice_detail b ON a.device_id = b.device_id
WHERE a.university = '浙江大学';
```

**不是「有歧义才加」，是「永远加」。** 加表、改表的时候不会突然崩。

### 规则 2：三表连接 = 先找「桥」

三张表两两比对公共字段，找出谁跟谁能接上。

```text
user_profile  --device_id-->  question_practice_detail  --question_id-->  question_detail
   (a)                                (b)                                (c)
```

`a` 和 `c` 没有任何公共字段，**必须穿过 `b`**。

**写法顺序：先跑通两张表，再加第三张。** 九成三表题的失败，都是没验证前两张表就直接连了第三张。

**第二个 `ON` 引用的是 `b.question_id`，不是 `a.`** —— `ON` 两边必须是真实存在的列。

### 规则 3：LEFT JOIN 之后统计要小心

```sql
COUNT(*)                    -- 数的是「连接后的行数」，会把 NULL 补出来的行也算上
COUNT(b.question_id)        -- 数的是「实际有记录的条数」
COUNT(DISTINCT a.device_id) -- 数的是「有多少个用户」
```

> 题目问「多少人」一律用 `COUNT(DISTINCT 主键)`，问「多少条记录」用 `COUNT(右表的列)`。

---

## 三、UNION ALL vs WHERE OR

**不是写法的区别，是结果集的区别。**

| 写法 | 同时满足两个条件的行 | 说明 |
|---|---|---|
| `WHERE a OR b` | 出现 **1 次** | 逐行判断，天然不重复 |
| `UNION ALL` | 出现 **2 次** | 两个结果集直接摞起来，不去重 |
| `UNION` | 出现 **1 次** | 摞起来后去重，但要多做一次排序，慢 |

```sql
-- 题目要求「不去重」时用这个
SELECT device_id, gender, age, gpa FROM user_profile WHERE university = '山东大学'
UNION ALL
SELECT device_id, gender, age, gpa FROM user_profile WHERE gender = 'male';
```

> **硬规则：`UNION` 上下两个 SELECT 必须列数相同、类型兼容、顺序对应。** 少一列就报错。

---

## 四、CASE WHEN 分档

### 基本用法

```sql
SELECT CASE WHEN age >= 25 THEN '25岁及以上'
            ELSE '25岁以下' END AS age_cut,
       COUNT(*) AS number
FROM user_profile
GROUP BY age_cut
ORDER BY age_cut;
```

### 三个坑

**① 字符串必须用单引号**

```sql
THEN "25岁及以上"   -- ❌ MySQL 能跑，换库/开 ANSI_QUOTES 立刻报错
THEN '25岁及以上'   -- ✅ 双引号是标识符（表名列名）专用的
```

**② NULL 会掉进 ELSE（必考）**

`age` 是 NULL 时，`NULL >= 25` 的结果是 **NULL 而不是 false**，`WHEN` 只认真，所以直接走 `ELSE` —— **年龄缺失的用户被算进「25岁以下」，而且不报错。**

```sql
CASE WHEN age >= 25 THEN '25岁及以上'
     WHEN age <  25 THEN '25岁以下'
     ELSE '年龄未知' END
```

**③ `GROUP BY` 里没有 `AS`**

`AS` 只能出现在四处：`SELECT` 列表、`FROM` 子查询、CTE、表别名。`GROUP BY` / `WHERE` / `HAVING` / `ORDER BY` 只能**引用**别名，不能声明。

```sql
GROUP BY CASE WHEN ... END AS age_cut   -- ❌ near 'AS age_cut'
GROUP BY age_cut                        -- ✅ 引用 SELECT 的别名（MySQL/PG/Hive 支持）
GROUP BY CASE WHEN ... END              -- ✅ 重复表达式，最保险
```

---

## 五、今天踩的坑（按时间顺序）

| # | 错误 | 教训 |
|---|---|---|
| 1 | `WHERE` 写在 `GROUP BY` 后面 | 子句顺序是语法强制，不按你的逻辑走 |
| 2 | 字符串用双引号 | 永远单引号 |
| 3 | `GROUP BY ... AS age_cut` | `AS` 只在产出列的地方 |
| 4 | `COUNT(*)` 当作记录数 | INNER 时等价，换 LEFT 就崩 |
| 5 | `ORDER BY` 少排序键 | GROUP BY 几个字段就排几个，否则行序不稳、判题挂 |
| 6 | `device_id` 当默认占位符 | 先确定列，再填数字 |

---

## 六、待学（按优先级）

- [ ] 窗口函数 `ROW_NUMBER` / `RANK` / `SUM() OVER()` —— 占面试 20%
- [ ] 子查询 / CTE（`WITH`）
- [ ] 日期函数：`DATEDIFF`、`DATE_FORMAT`
- [ ] 留存率 / 漏斗题型（牛客通过率低于 40% 的那批）
