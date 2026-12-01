# Day 6 · 窗口帧、索引友好写法、留存分析

> 2026-12-01 · 连续登录 N 天（日期版）· 帕累托累计占比 · LC 550 · 7 日留存（cohort）

---

## 〇、今天的两条主线

**上午**：把 Day 5 的「连续 3 行」推向真正的面试题「连续 N 天登录」。模板没变，但多了一道坎：**日期不能直接减 `row_number()`**。

**晚上**：把窗口函数用到真实业务口径上（留存率），并第一次面对一个此前从没认真想过的问题——

> **能跑通 ≠ 写对了。** 同一道题有三种写法都能 AC，但只有一种能用上索引。

Day 5 的「待学」里写着两条，今天全部补完：连续 N 天登录、窗口帧。

---

## 一、连续登录 N 天（日期版）

### 1. 差值法：为什么有效

把每个用户的登录日期**按顺序编号**，然后做减法：

```
login_date  row_number  差值
11-01       1           11-01 - 1
11-02       2           11-02 - 2
11-03       3           11-03 - 3
11-05       4           11-05 - 4   ← 断档，差值变了
11-06       5           11-06 - 5
```

**日期连续 ⇒ 每行都往前挪一天，行号也每行加一，两者同步 ⇒ 差值恒定。**
**一旦断档，日期少挪了一天，差值就变了。**

差值相同的行，就是同一段连续。

### 2. 完整写法

```sql
with t as (
    select user_id,
           login_date,
           to_days(login_date)
             - row_number() over (partition by user_id order by login_date) as grp
    from login
)
select user_id,
       min(login_date) as start_date,
       max(login_date) as end_date,
       count(*)        as days
from t
group by user_id, grp
having count(*) >= 3;
```

求「每人最长连续天数」需要两层聚合：

```sql
with t as ( ... ),
seg as (
    select user_id, count(*) as days
    from t
    group by user_id, grp
)
select user_id, max(days) as max_consecutive
from seg
group by user_id;
```

### 3. 三个坑（都踩过）

**坑 1 · 日期不能直接减行号**

```sql
login_date - row_number() over (...)   -- ✗ 断成两截
```

`DATE` 参与减法时按 `YYYYMMDD` 编码成八位整数，**减法不进位**：

```
2026-11-01 - 3 = 20261101 - 3 = 20261098   ← 不是 2026-10-29
```

所以连续三天会被切成两段。必须转成「天数轴」再减：

```sql
to_days(login_date) - row_number() over (...)                    -- ✓
datediff(login_date, '2020-01-01') - row_number() over (...)     -- ✓
```

**坑 2 · `row_number()` 漏写 `order by`**

```sql
row_number() over (partition by user_id)   -- ✗ 不报错，但编号顺序不确定
```

编号一旦乱，差值全乱，**结果静默错误**。窗口函数的 `order by` 是必写项，不是可选装饰。

**坑 3 · `grp` 会跨用户撞车**

```sql
group by grp          -- ✗ 用户 A 的第 1 段和用户 B 的第 1 段可能同号
group by user_id, grp -- ✓
```

**分区键是「用户内部」的，出了分区就不唯一。**

### 4. 判断「要不要回表」的唯一标准

601 和连续登录看起来很像，但一个要回表、一个不用：

> **`group by` 之后，你想要输出的列还在不在？**

- 601 要输出「连续段的起止日期 + 人数」→ 日期已丢失 → 必须用 `where grp in (...)` 回原表
- 连续登录只要 `user_id` 和段长 → 没丢 → `group by ... having count(*) >= 3` 直接出

**列还在 → 不用回；列丢了 → 必须回。** 不用背题型，问这一句就够。

---

## 二、窗口帧（`ROWS BETWEEN`）

### 1. 默认帧决定了一切

| 情况 | 默认帧 | 效果 |
|---|---|---|
| `over()` 不写 `order by` | 整个分区 | 全局聚合值，每行相同 |
| `over(order by x)` | `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | **累计到当前行** |

`SUM() OVER (ORDER BY dt)` 之所以是累计，不是因为它叫 SUM，而是因为默认帧包含 `CURRENT ROW`。

### 2. `LAST_VALUE` 为什么「失效」

```sql
last_value(amount) over (order by dt)   -- ✗ 每行返回自己的值
```

不是函数有 bug，是**默认帧只到当前行**——「当前行」就是这一帧的最后一行，所以 `last_value` 只能是它自己。

修法：

```sql
last_value(amount) over (
    order by dt
    rows between unbounded preceding and unbounded following
)   -- ✓ 帧拉到整组
```

**遇到「窗口函数结果不对」，先看帧，再看函数。**

### 3. `ROWS` vs `RANGE`

| | 依据 | 并列值 |
|---|---|---|
| `ROWS` | 物理行数 | 逐行推进 |
| `RANGE` | 排序键的值 | **并列值一起纳入** |

默认是 `RANGE`。纪律：**一律显式写 `ROWS BETWEEN`。**

本题看不到差别，是因为 `group by dt` 之后 `dt` 天然唯一，`RANGE` 找不到并列值。差别的真实现场是**不聚合、直接对明细行开窗**：

```
11-01 有两行 120、80
ROWS  → 120、200    逐行推进，看得到「当天累计到一半」
RANGE → 200、200    并列一起纳入，看不到中间状态
```

---

## 三、帕累托：累计占比

### 题目

`orders(order_id, dt, amount)`，按天累计金额与累计占比。

### A 版：不拆层

```sql
select dt,
       sum(amount) as day_amount,
       sum(sum(amount)) over (
           order by dt rows between unbounded preceding and current row
       ) as cum_amount,
       round(
           sum(sum(amount)) over (
               order by dt rows between unbounded preceding and current row
           ) * 100 / sum(sum(amount)) over ()
       , 2) as pct
from orders
group by dt
order by dt;
```

能跑，但 `round` 里嵌三层聚合、横跨三行，同一表达式写了两遍。

### B 版：CTE 拆层（推荐）

```sql
with t as (
    select dt, sum(amount) as day_amount
    from orders
    group by dt
)
select dt,
       day_amount,
       sum(day_amount) over (
           order by dt rows between unbounded preceding and current row
       ) as cum_amount,
       round(
           sum(day_amount) over (
               order by dt rows between unbounded preceding and current row
           ) * 100 / sum(day_amount) over ()
       , 2) as pct
from t
order by dt;
```

### A / B 的分工

| | 解决了什么 | 没解决什么 |
|---|---|---|
| CTE 拆层 | `amount` 已被聚合掉 → 外层能直接引用 `day_amount` 这个**列名** | **别名不能同层复用** → 累计表达式仍要写两遍 |

> **CTE 解决「列不存在」，不解决「名字不能用」。**

### 验算

| dt | day_amount | cum_amount | pct |
|---|---|---|---|
| 2026-11-01 | 200 | 200 | 20.00 |
| 2026-11-03 | 200 | 400 | 40.00 |
| 2026-11-05 | 160 | 560 | 56.00 |
| 2026-11-08 | 440 | 1000 | 100.00 |

---

## 四、LC 550 · 次日留存

```sql
select round(avg(a.event_date is not null), 2) as fraction
from (
    select player_id, min(event_date) as login
    from activity
    group by player_id
) p
left join activity a
       on p.player_id = a.player_id
      and a.event_date = date_add(p.login, interval 1 day);
```

### 技巧：布尔值求平均即占比

`a.event_date is not null` 返回 0 / 1，`avg` 求平均 = 满足条件的行数 / 总行数。

因为子查询 `p` 一人一行，分母天然是玩家总数。

> 这个技巧成立的前提是**布尔表达式永不为 NULL**。换成 `avg(a.event_date)` 立刻崩——见下。

### 三种 JOIN 写法的性能差

这是今天最值钱的一节。

| 写法 | 函数作用在谁身上 | 索引 |
|---|---|---|
| `date_sub(a.event_date, interval 1 day) = p.login` | 被驱动表 `a`（登录记录，行多） | 死，全表扫 |
| 派生表预计算 + `p.login = a.date` | 优化器 merge 后还原成上一行；或物化成无索引临时表 | 仍死 |
| `a.event_date = date_add(p.login, interval 1 day)` | **驱动表 `p`（玩家，行少）→ 得到常量** | **活，eq_ref** |

**为什么派生表那条也不行？** 派生表只有两条出路：

1. **merge**：没聚合 / 没 `distinct` / 没 `limit` → 优化器把子查询摊平进外层，`p.login = date_sub(a.event_date, ...)` —— **函数又回到 `a.event_date` 身上**
2. **materialize**：先全表算一遍 `date_sub` 塞进临时表 → 临时表无索引，且计算成本已经付过

**两条路都不省。派生表不是优化，只是把同一个函数换个地方写。**

### 核心原理

> **索引是按「列的原值」排序的。列一旦被函数包住，原值就不存在了，索引无从查找。**
>
> **函数要放在小的那一侧，让它的结果成为常量，再去查大表的索引。**

这比「函数不能放等号左边」这句口诀有用得多——口诀救不了你，因为你可能把 `datediff` 当成「已经修好了」。

### `EXPLAIN` 的 `type` 速查

| type | 含义 |
|---|---|
| `ALL` | 全表扫描 |
| `index` | 扫整棵索引树 |
| `range` | 索引范围查找 |
| `ref` | 非唯一索引等值，**可能匹配多行** |
| `eq_ref` | **主键 / 唯一索引「全列等值」，一行对一行** |
| `const` | 常量查找，最多一行 |

550 的 `a` 表：`player_id` 与 `event_date` **两列都等值** → 主键全列约束 → `eq_ref` / `key=PRIMARY` / `rows=1`。

若只约束 `player_id`（一个玩家有多次登录）→ 退化为 `ref`。

**`ref` 和 `eq_ref` 的唯一区别：能不能保证「一行对一行」。**

### 两个计数陷阱

```sql
avg(a.event_date)              -- ✗ 日期当数字求平均 → 20160302；NULL 被跳过，分母也错
avg(a.event_date is not null)  -- ✓ 布尔转 0/1，分母正确
```

**`DATE` 一进算术运算就不是日期，是 `YYYYMMDD` 八位整数。**

这和上午连续登录那个 `20261101 - 3 = 20261098` 是**同一个根因**，一天之内被咬两次。

判断需求再选函数：

- 要**天数差** → `datediff` / `to_days`
- 要**日期语义** → `date_add` / `date_sub`

---

## 五、7 日留存（cohort 视角）

### 口径：精确 D7

按**首登日期**分群，看这批新用户在「首登日 + 7 天当天」是否登录。

**只看第 7 天那一天**。中间的登录不算，第 9 天也不算——这就是「精确 D7」，也叫 D7 留存。

```
cohort 2026-11-01：user 1、2、4
共同的第 7 天 = 11-08
11-08 当天登录了谁？user 1 ✓、user 2 ✓、user 4 ✗
D7 留存 = 2 / 3 = 66.67%
```

### 写法

```sql
with ranked as (
    select user_id, min(login_date) as first_date
    from login
    group by user_id
)
select p.first_date                  as cohort_date,
       count(distinct p.user_id)     as new_users,
       count(a.login_date)           as d7_users,
       round(avg(a.login_date is not null) * 100, 2) as d7_rate
from ranked p
left join login a
       on p.user_id = a.user_id
      and a.login_date = date_add(p.first_date, interval 7 day)
group by p.first_date
order by cohort_date;
```

### 三个坑

**坑 1 · 分母 `count(*)` 依赖一个隐含前提**

`p` 里一人一行，`count(*)` 才等于 cohort 人数。

如果 `login` 按设备或渠道拆行（一个用户同一天两条记录），`count(*)` 会**重复计数**，分母虚高。

> **业务代码一律写 `count(distinct 主键)`。** 它不会错，而且不依赖「表设计一定唯一」这个假设。

**坑 2 · 分子不能 `count(*)`**

`LEFT JOIN` 没匹配上的行会补 NULL，`count(*)` 把 NULL 行也算进去，`count(a.login_date)` 才会跳过。

**坑 3 · `group by` 不能引用 CTE 没输出的列**

`ranked` 只输出 `{user_id, first_date}`，写 `group by p.login_date` 会报 `Unknown column`。

### 找首登：两种写法

```sql
-- 更省：每组取最小，不需要为每行算排名
select user_id, min(login_date) from login group by user_id

-- 更重：要对全表按 user_id 排序编号
select user_id, login_date from (
    select *, row_number() over (partition by user_id order by login_date) rn
    from login
) t where rn = 1
```

**用了窗口函数不代表比聚合函数强，要看它省不省。**

### 验算

| cohort_date | new_users | d7_users | d7_rate |
|---|---|---|---|
| 2026-11-01 | 3 | 2 | 66.67 |
| 2026-11-03 | 1 | 1 | 100.00 |
| 2026-11-05 | 1 | 0 | 0.00 |

---

## 六、今天最大的问题：层级封闭（一天 4 次）

Day 5 的「〇」节已经写过一遍层级封闭，今天它又出现了四次：

| # | 场景 | 病因 |
|---|---|---|
| 1 | `sum(day_amount) over (...)` | 同层引用别名 |
| 2 | `round(days_amount / ...)` | 同层引用别名（同一个病，换了位置） |
| 3 | CTE 定义了 `t`，外层写 `from orders` | CTE 白定义，且 `orders` 没这列 |
| 4 | `group by p.login_date` | CTE 只输出 `(user_id, first_date)` |

**报错 `Unknown column` 时，先回答两个问题：**

1. 这一层能看到哪些列？
2. 我要用的列，在不在里面？

### 强制检查动作

> **每写完一个子查询 / CTE，先写下它的「输出列清单」——它 SELECT 了什么，就只有什么。**
> **然后逐行扫外层，凡用到的列，问一句：在清单里吗？**

### 交卷前检查清单

- [ ] 题目说「百分比」→ 有没有 `* 100`
- [ ] 题目说「排序」→ 有没有 `order by`
- [ ] `count(*)` 换成 `count(distinct 主键)` 了吗
- [ ] 子查询输出列清单核对过了吗
- [ ] 函数有没有包住索引列
- [ ] `row_number()` / 窗口函数有没有漏 `order by`

---

## 七、今日复盘

### 技术上的三个收获

**1. 从「会写」到「写得快」**

同一道 550，三种写法都能 AC。今天第一次意识到这件事——

> **判题器只判断结果对不对，不判断你写得好不好。**

学生时代做题，对了就行。工作里写 SQL，慢 100 倍也是「对」的，但会拖垮整个报表链路。

**2. 聚合和窗口不是对立的**

`sum(sum(amount)) over (...)` 这种「聚合套窗口」的写法，是今天才建立的直觉：

- 先 `GROUP BY` 把数据压缩到目标粒度
- 再 `OVER` 在这个粒度上做累计、排名、占比

**粒度 → 再加工。** 这两个动作是串联的，不是选一个。

**3. 日期的两种语义**

`DATE` 在 SQL 里有两种身份：**时间点** 和 **八位整数**。

同一个 `2026-11-01`，`date_add` 认它是日期，`- 3` 认它是 `20261101`。

**用哪个函数，取决于你要的是「日期」还是「差值」，不取决于哪个看起来更顺手。**

### 方法上要改的

**① 题目要求要逐条圈出来**

今天两次漏 `* 100`（帕累托、7 日留存），一次漏 `order by`（7 日留存）。

题面里的每个字都是约束，不是修辞。**动手前先把要求编号写下，最后逐条对。**

**② 先手算，再写 SQL**

今天只有 7 日留存做到了「先纸上算三行预期结果」。这条要变成固定动作：

> 手算的预期结果和 SQL 跑出来的对不上时，**先怀疑自己的推导，再怀疑 SQL**。

顺序反了，就变成了「改 SQL 直到它符合我的想象」——那是拟合，不是解题。

**③ 不要用「我明白了」结案**

今天说过一次「我已经明白了」，被要求验证时又磨了半小时。

**能说清楚 ≠ 能写出来，能写出来 ≠ 能一次写对。** 验证只能靠产出。

---

## 八、待学

1. **漏斗分析** —— 转化率、步骤流失，真实业务口径，LeetCode 上没有对应题
2. **同环比 / 累计值** —— `LAG` 跨期对比、MoM / YoY
3. **复购与用户分层** —— RFM、复购率、`NTILE` 分桶
4. **`ROWS BETWEEN` 的滑动窗口** —— 移动平均、滚动 7 日活跃
5. **`EXPLAIN` 实操** —— 需要本地 MySQL 环境，光靠推导不够
6. **索引设计** —— 复合索引的列顺序、最左前缀
