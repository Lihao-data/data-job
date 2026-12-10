# SQL 速查 · 遇到一次记一次

> 只记真正用过的，每条都有出处（哪个项目、哪段脚本）。不抄语法手册。

## 一、窗口函数

### 1. `over()` 空括号 = 全表当一个窗口

```sql
select layer, count(*) as cust,
       round(100 * count(*) / sum(count(*)) over (), 2) as pct
from temp_04
group by layer;
```

**用途**：算占比时不用再写一个子查询去查总数。

**要点**：`sum(count(*)) over ()` 两层聚合不是笔误——内层 `count(*)` 是分组计数，外层 `sum(...) over ()` 把各组的计数再加起来，得到全表总数。窗口函数在 `group by` **之后**执行，所以它看到的是分好组的结果。

**出处**：`07-customer-retention.sql` 第二段复购分层。

### 2. `over(partition by ...)` = 分组内算，但不合并行

```sql
select stock_code, description, cnt,
       row_number() over (partition by stock_code order by cnt desc, length(description) desc, description) as rn
from ...
```

**用途**：组内排名、组内取第一条。行数不变，只多一列。

**坑**：排序键有并列时必须给足 tie-breaker。`dim_product` 取众数那次，只写 `order by cnt desc` 会让并列的 18 个商品名随机选一个，每次跑结果不同。加了 `length(description) desc, description` 才可重复。

**出处**：`03-dim-product.sql` 取商品名众数。

### 3. `row_number()` 取每组第一条 = 去重保留最新

```sql
select * from (
  select t.*, row_number() over (partition by 去重键 order by 时间 desc) as rn
  from t
) x where rn = 1;
```

**用途**：一个客户多条记录，只留最新一条。比 `group by` + `max` 更灵活，因为能保留同一行的其他列。

**坑**：`rn` 不能写在 `where` 里（窗口函数在 `where` 之后才执行），必须套一层子查询或 CTE。

### 4. `sum() over (order by ...)` = 累计求和

```sql
sum(amount) over (partition by customer_id order by dt
                  rows between unbounded preceding and current row) as cum_amt
```

**用途**：累计消费、累计进电梯人数（LC 1204）这类题。

**坑**：不写 `rows between ...` 时，默认帧是 `range between unbounded preceding and current row`，**日期有重复值时会把同一天的全部算进来**。要精确到行就显式写 `rows`。

## 二、条件聚合（行转列 / pivot）

### 5. `max(case when ... end)` 把行上的值搬到列上

```sql
select cohort,
       max(case when n=0 then cnt end) as m0,
       max(case when n=1 then cnt end) as m1
from cohort_02
group by cohort;
```

**用途**：长表转宽表。`n` 的每个取值变成一列。

**为什么必须套聚合**：`group by cohort` 之后，一个 cohort 的 10 行被压成一行。裸的 `case when n=0 then cnt end` 是逐行求值的，会在组内给出 10 个值（1 个数字 + 9 个 NULL），MySQL 不知道填哪个，直接报：

```
ERROR 1055: Expression #2 of SELECT list is not in GROUP BY clause
and contains nonaggregated column ... which is not functionally dependent
```

**为什么用 `max` 不用 `sum`**：两个都能压成一行，但 `sum` 遇到重复数据会把值加在一起（452 + 452 = 904），悄悄给出 2 倍；`max` 只取一个，不膨胀。**用 `sum` 你永远发现不了重复。**

**出处**：`07-customer-retention.sql` 第四段留存矩阵。

### 6. 没有的格子留 NULL，不要填 0

`max(case when n=5 then cnt end)` 在整组都没有 `n=5` 时返回 `NULL`——这正是想要的。

**坑**：`case when ... else 0 end`、`sum(...)`、`coalesce(...)` 都会把「没观测到」变成「0」。**0 和 NULL 在分析里是两件事**：0 是「这个月一个人都没回来」，NULL 是「这个月还没发生」。

**出处**：同上，`2011-12` cohort 的 m1–m12。

## 三、日期

### 7. `period_diff` 只吃纯数字的「年月」

```sql
period_diff(replace(ym,'-',''), replace(cohort,'-',''))   -- '201105','201103' -> 2
```

**坑（实测）**：

| 入参 | 结果 |
|---|---|
| `'201105','201103'` | `2` ✓ |
| `'201113'` | **ERROR 1210** 月份 13 |
| `'201100'` | **ERROR 1210** 月份 00 |
| `''` | **ERROR 1210** 空串 |
| `'2011-05'` | `0`——**不报错，静默给错** |
| `'20111209'` | `116`——**不报错，垃圾值** |

后两种最危险：格式错了不一定报错。所以别用字符串拼 `YYYYMM`。

**更稳的写法**（不碰字符串拼接，天然不会 1210）：

```sql
(year(ym_date) * 12 + month(ym_date)) - (year(cohort_date) * 12 + month(cohort_date))
```

**出处**：`07-customer-retention.sql` 第三段。

### 8. 函数包住索引列 = 索引失效

```sql
where date_format(dt,'%Y-%m') = '2011-03'    -- 用不上 dt 上的索引
where dt >= '2011-03-01' and dt < '2011-04-01'  -- 能用
```

**踩的时候**：12-07 做 `06-monthly-top5` 时，`group by date_format(dt,'%Y-%m')` 让分区裁剪失效，被迫全表扫。

## 四、NULL 三条

### 9. `count(distinct a,b)` 会把含 NULL 的整行丢掉

`count(distinct customer_id, invoice)` 里只要有一列是 NULL，这行不计数。12-07 查 adjust 的去重返回 0，就是因为 `customer_id` 有 NULL——**不是没有数据，是数据被静默跳过了**。

### 10. `not in (子查询含 NULL)` 返回空集

`x not in (1,2,NULL)` 等价于 `x <> 1 and x <> 2 and x <> NULL`，最后一项永远是 `unknown`，整个条件不成立。子查询结果里可能有 NULL 时，用 `not exists` 或加 `where 列 is not null`。

### 11. `= null` 永远不成立

`col = null` 返回 `unknown`，不是 `true`。必须写 `col is null`。12-03 做 LC 183 时踩过。

## 五、聚合与分组

### 12. `count(*)` 数的是行，不是业务对象

一个客户一个月可能下 5 单，`count(*)` 得 5，`count(distinct invoice)` 得单数，`count(distinct customer_id)` 得人数。写之前先想清楚分子分母是什么。

**踩的时候**：12-07 DWD 验收时把 `count(*)` 当成「不同订单数量」，输出里出现了 `as 不同订单数量`，被指出来两次。

### 13. `group by` 的列名与 `select` 别名同名，有歧义

```sql
select customer_id, date_format(dt,'%Y-%m') as dt   -- 别名 dt 撞源列 dt
from ...
group by customer_id, dt        -- 这个 dt 指哪个？MySQL 解析成别名，但不保证
```

**改法**：别名换个名字（`as ym`）。别赌优化器的解析规则。

**出处**：`07` 第三段 `temp_06`。
