# Day 7 · 转化漏斗与会话划分

> 2026-12-02 · MySQL 8.0.44 本地实例 + `practice` 库 · 主题：漏斗分析、渠道归因、会话划分（真实业务口径）

---

## 〇、今天的三条主线

1. **搭起能看执行计划的环境**——MySQL 8.0.44 装在 `D:\Develop\mysql-8.0.44-winx64`，`practice` 库里建了 `activity` / `login` / `orders` / `user_event` 等练习表。昨天只能靠推导的 `eq_ref`，今天见到了真值。
2. **漏斗分析**——从「三问定口径」到「四层拆分」到「两种口径对比」，再加分渠道版本的首触/末触归因。这是 LC 上没有、但面试必考的东西。
3. **会话划分（session）**——「30 分钟无操作算新会话」。它和连续登录长得像，但底层范式完全不同，区别在于「间隔恒定」还是「间隔有阈值」。

---

## 一、环境与 `EXPLAIN` 实证

`sql/practice-init.sql` 可一键还原环境。三个启动/连接脚本在 MySQL 目录下：

| 脚本 | 用途 |
|---|---|
| `start-mysql.bat` | 启动服务，窗口不能关 |
| `mysql-cli.bat` | 连到 `practice` 库 |
| DBeaver / DataGrip | 图形客户端，写多行 SQL 用这个 |

### 昨天那道判断题的实测结果

同一条 LC 550，三种写法：

| 写法 | type | key_len | ref | Extra |
|---|---|---|---|---|
| A `a.event_date = date_add(p.login, interval 1 day)` | **eq_ref** | **7** | `p.player_id,func` | Using index |
| B `date_sub(a.event_date, interval 1 day) = p.login` | ref | 4 | `p.player_id` | Using where; Using index |
| C 派生表 + `p.login = a.dt` | ref | 4 | `p.player_id` | Using where; Using index |

三个结论：

1. **`key_len` 7 = `player_id`(INT 4 字节) + `event_date`(DATE 3 字节)**。掉到 4 就说明主键第二列被弃用了。
2. **`type` 从 `eq_ref` 退化成 `ref`**，正是「函数包住索引列」的直接后果。
3. **写法 C 的 `table` 列显示 `activity` 而不是 `<derived3>`**——优化器把派生表 merge 回去了，派生表不构成优化。

> `ref` 列里的 `func` 表示「在驱动表那一侧算出来的常量」，不是一个列名。

---

## 二、漏斗三问：写 SQL 之前必须先定

### 问题 ① 分母是谁

「浏览 → 加购」的转化率，分母是「全部用户」还是「有效浏览用户」？

两种口径算出来的数不一样，而且**都不算错**，错的是不说明。

### 问题 ② 顺序要不要管

用户先支付、后浏览，算不算「到达浏览」？

- 只看「有没有这条记录」→ 宽松
- 要求「浏览必须早于支付」→ 严格

### 问题 ③ 时间窗口要不要卡

10-20 浏览、11-02 下单，跨 13 天，算不算同一次转化？

- 不卡 → 只要发生过就算
- 卡 N 天 → `JOIN` 里要写 `and 后一步时间 < 前一步时间 + interval N day`

### 三问的共同点

**它们不改语法，只改口径；而口径错了，SQL 跑得通、不报错、数字还很好看。** 这和 `avg(event_date)` 返回 `20160302` 是同一类错误。

---

## 三、实现：必须拆四层

漏斗题写不出来，九成是因为把四层压成了一层。**每层的行数就是验收标准：**

| 层 | 输出 | 行数 |
|---|---|---|
| 1 | 明细 | 19 |
| 2 | 一人一行，四个时间 | **7** |
| 3 | 一人一行，四个 0/1 判定 | **7** |
| 4 | 汇总成四行 | **4** |

**行数不对就停，别往下写。** 这是这道题真正的考试内容——不是 SQL 语法，是「增量验证」的工作方法。

### 第 2 层：行转列

```sql
select
    user_id,
    min(case when event = 'view'  then event_time end) as view_time,
    min(case when event = 'cart'  then event_time end) as cart_time,
    min(case when event = 'order' then event_time end) as order_time,
    min(case when event = 'pay'   then event_time end) as pay_time
from user_event
group by user_id;
```

两个要点：

- **`case when ... then ... end` 不写 `else` 时默认 `NULL`**，没匹配上就是 NULL。
- **`min()` 跳过 NULL**，所以 `min(case when ...)` 的含义是「这种行为最早的那次，没有就 NULL」。用户重复浏览两次，取第一次。

### 第 3 层：判定要满足「阶梯」

到达第 N 步 = 前 N 步都有值，且时间严格递增。

```sql
case when view_time is not null
          and (pay_time is null or view_time < pay_time)
          and cart_time is not null and view_time < cart_time
          and order_time is not null and cart_time < order_time
          and pay_time is not null and order_time < pay_time
     then 1 else 0 end as is_pay
```

两个坑：

- **不能引用同层的 `is_cart` 别名**（层级封闭）。所以每个 `case` 都要把前置条件重新写一遍。
- **`DATETIME` 不能当布尔值用**，`cart_time and pay_time` 是错的，必须 `cart_time is not null and pay_time is not null`。

### 第 4 层：`union all` 竖起来

```sql
select 1 as step_no, 'view' as step_name, sum(is_view) as users from temp
union all
select 2, 'cart',  sum(is_cart)  from temp
union all
select 3, 'order', sum(is_order) from temp
union all
select 4, 'pay',   sum(is_pay)   from temp
order by step_no;
```

`union all` = 上下拼接，把「横着的一行四列」变成「竖着的四行」。

---

## 四、两种口径，差 24 个百分点

同一份数据（`user_event`，19 行 7 个用户）：

| 步骤 | 严格漏斗（逐级经过） | 行为覆盖（只看有没有发生） |
|---|---|---|
| view | 6 | 7 |
| cart | 3 | 3 |
| order | 2 | **4** |
| pay | 2 | 4 |
| 整体转化 | **2/6 = 33.33%** | **4/7 = 57.14%** |

### 为什么口径 B 会出现 133%

`order` 是 4 人，`cart` 是 3 人 → `4/3 = 133.33%`。

原因：**口径 B 的分子和分母不是同一个集合**。user 3 和 user 5 直接下单、跳过加购，在 B 里被算进 order，却从没进过 cart。

**转化率超过 100%，说明你的分子分母口径不一致，不是数据有问题。**

### 两者的用途

| 口径 | 名字 | 回答的问题 |
|---|---|---|
| A 严格漏斗 | 用户旅程 / funnel conversion | 有多少人**完整走完**这条路 |
| B 行为覆盖 | 功能渗透率 / penetration | 有多少人**用过**这个功能 |

**两个都能算，混用才是错的。** 老板问「支付转化率是多少」，你必须先反问一句「是走完流程的转化，还是付过款的人占比」——不然报表必然对不上。

### 整体转化率

`整体转化 = 最后一步人数 / 第一步人数`，它**永远单调递减**。

而「步骤间转化率」的分母每步都换，所以可以忽高忽低（本题 50% → 66.67% 是上升的）。**两个数不是一回事，别混着说。**

---

## 五、分渠道：把「事件属性」压成「用户标签」

渠道挂在**每条事件**上，一个用户可能有好几个渠道。而漏斗数的是**人**，所以必须先把它压成「一人一个渠道」。

### 四种归因方式

| 方式 | 规则 | 各渠道人数之和 |
|---|---|---|
| 首触 first touch | 归首次出现的渠道 | = 总人数 ✅ |
| 末触 last touch | 归转化前最后一次接触的渠道 | = 总人数 ✅ |
| 多计 | 每个渠道各记一次 | > 总人数 ❌ 回不去 |
| 剔除跨渠道 | 只留单一渠道用户 | < 总人数 ❌ 样本少 |

> **只有「一人一个渠道」的规则，各渠道人数加起来才等于总人数。** 多计那套在漏斗里不能用——没法把两边的转化率加权回总体。

**漏斗默认用首触**：它回答「这批用户从哪来、走完了多少」，是 cohort 视角。末触回答的是「这单生意记在谁头上」，那是投放 ROI 考核。**面试里先说这句话，比写对 SQL 更能证明懂业务。**

### 实现

```sql
-- 首触
first_value(channel) over (partition by user_id order by event_time) as ch

-- 末触（窗口帧必须写全）
last_value(channel) over (partition by user_id order by event_time
    rows between unbounded preceding and unbounded following) as ch
```

**`last_value` 的默认帧是「到当前行」**，不写完整帧，每一行返回的都是它自己——等于没做归因，而且不报错。这是 `LAST_VALUE` 坑的第二次实战。

### 加维度后必须改的三处

1. `union all` 的**每一段**都要 `group by ch`
2. **`lag` 必须 `partition by ch`**，否则小红书第一行会拿抖音最后一行当分母（实测 `4/2 = 200%`）
3. 最外层 `order by ch, step_no`

### 除零

```sql
case when prev_users is null then 100.00
     else round(users * 100.0 / nullif(prev_users, 0), 2) end as conv_rate
```

- `0/0` 在 MySQL 里**返回 NULL，不报错**
- 「第一行没有上一行」和「上一行为 0」是两件事，分开处理

### 归因口径的威力（同一份数据）

| 渠道 | 首触 view→cart→order→pay | 末触 view→cart→order→pay |
|---|---|---|
| douyin | 3 → 3 → 3 → 3 | 2 → 2 → 2 → 2 |
| xiaohongshu | 4 → 1 → 0 → 0 | 5 → 2 → 1 → 1 |

user 8 从抖音进来、在小红书成交。**一个人，让小红书的成交从 0 单变成 1 单。**

完整脚本：`sql/funnel-channel.sql`（含建表与 23 行数据）。

---

## 六、会话划分：从「间隔恒定」到「间隔阈值」

### 业务定义

**用户在 30 分钟内没有任何操作，视为会话结束；下一次操作开始一个新会话。**

这是所有行为分析的地基：DAU/MAU、人均时长、页面停留、路径分析，全都建立在会话之上。

### 为什么差值法在这里失效

连续登录用的是 `值 - row_number()` 恒定即同组，它能成立靠一个隐含前提：

> **同一个分组内，相邻两行的时间间隔必须恒定。**

- **连续登录**：单位是「天」，连续就意味着每天恰好 `+1`。行号也 `+1`，所以差值恒定。
- **会话划分**：`09:00 → 09:10` 隔 10 分钟，`09:10 → 09:50` 隔 40 分钟，行号都只 `+1`。**时间增量不固定，差值自然是乱的。**

**这不是「差值法不管用」，而是「间隔恒定」这个前提不存在。**

### 两种分组范式

| 场景 | 特征 | 解法 |
|---|---|---|
| 连续登录、连续编号 | 相邻间隔**恒定** | **差值法**：`值 - row_number()` 恒定即同组 |
| 会话、停留、「超过 N 就断开」 | 相邻间隔**有阈值** | **打标 + 累积求和**：超阈值记 1，再 `sum() over` 累加 |

**不要背题，要认特征。** 看到「连续」「相邻差 1」想差值法；看到「超过 N 分钟/天」想打标累加。

### 三层实现

```sql
-- 第 1 层：取上一次操作时间，算间隔
with t as (
  select user_id, visit_time,
         timestampdiff(minute,
             lag(visit_time) over (partition by user_id order by visit_time),
             visit_time) as gap
  from user_visit
),
-- 第 2 层：超阈值打 1，累积求和得到会话编号
flagged as (
  select user_id, visit_time,
         sum(case when gap is null or gap > 30 then 1 else 0 end)
             over (partition by user_id order by visit_time
                   rows between unbounded preceding and current row) as session_no
  from t
)
-- 第 3 层：按会话聚合
select user_id, session_no,
       min(visit_time) as start_time,
       max(visit_time) as end_time,
       timestampdiff(minute, min(visit_time), max(visit_time)) as duration_min,
       count(*) as events
from flagged
group by user_id, session_no
order by user_id, session_no;
```

`gap is null` 那一支不能漏——**每个用户的第一行没有上一行**，不判它就丢掉第一个会话。

累加之后 `session_no` 天然是 `1,2,3…`，因为标记列是 1/0，前缀和就是编号。

### `timestampdiff` 的三个细节

```sql
timestampdiff(minute, '2026-11-01 09:00', '2026-11-02 10:30')  -- 1530  完整时间差换算成分钟
minute('2026-11-02 10:30')                                     -- 30    只取分钟字段
timestampdiff(minute, '2026-11-01 09:00', '2026-11-01 09:30:59') -- 30  ⚠️ 向零截断
```

- **`timestampdiff` 算完整时间差再换算，取整且向零截断。** `09:30:59` 实际超 30 分钟，函数返回 30。
- 数据精确到秒时，要么用 `timestampdiff(second, ...) > 1800`，要么在结论里写明「按分钟取整判断」。
- `datediff` 只看日期、不看时间（`09:00` 和 `23:00` 的 `datediff` 是 0）。

**三个函数分工：`timestampdiff` 精确到单位、`datediff` 只看日期、`minute()` 只取字段。**

### 三个必须表态的边界

| 边界 | 选择 | 后果 |
|---|---|---|
| 恰好间隔 30 分钟 | `> 30` 合并 / `>= 30` 拆开 | 差一个会话，且不报错 |
| 跨零点（23:50 → 次日 00:10） | 用 `timestampdiff` 天然不拆；按日期分组就拆错 | 日期分组是最常见的错法 |
| 同一秒两条记录（gap = 0） | 同一会话，`events` 记 2 | 说明数据存在重复上报 |

### 时长别用「间隔求和」

`sum(gap)` 数学上成立（组内首尾相消），但**每个间隔都被截断过一次，误差会累积**：

```sql
-- 推荐：直接用首末时间算，不经中间截断
timestampdiff(minute, min(visit_time), max(visit_time)) as duration_min
```

标准写法一行搞定，还省掉一个「把超阈值间隔归零」的中间 CTE。

### 会话数用 `count(*)`，不要用 `max(session_no)`

```sql
-- ❌ 现在等价，加了过滤条件就错
select user_id, max(session_no) as session_cnt ...
-- ✅ 数个数就用 count
select user_id, count(*) as session_cnt ...
```

`session_no` 从 1 连续编号时 `max = count`，但**一旦 `where duration_min > 0` 过滤掉中间某个会话，`max` 还是那个大数，`count` 才是真值**——数字凭空多出几个，不报错。

> **规则：数个数用 `count(*)`。** 依赖「编号从 1 连续且不过滤」是隐含前提，不该依赖。

完整脚本：`sql/session.sql`（含建表与 15 行数据）。

---

## 七、`lag` 的第三个参数

第一行没有「上一行」，`lag(users) over (order by step_no)` 返回 NULL，转化率就成了 NULL。

两种写法：

```sql
-- 写法一：用默认值吃掉第一行（能跑，但读者要停下来想）
lag(users, 1, users) over (order by step_no)

-- 写法二：显式处理 NULL（推荐）
ifnull(round(users * 100.0 / lag(users) over (order by step_no), 2), 100.00)
```

**「聪明代码」在团队里的成本，通常高于它省下的那几个字符。** 写法一虽然正确，但半年后没人一眼看懂。

---

## 八、坑清单（今天新增）

| # | 坑 | 后果 |
|---|---|---|
| 11 | `WITH` 只能出现一次，多个 CTE 用逗号连 | 语法报错 |
| 12 | 派生表里加了 `event` 列却没进 `group by` | 一人变四行，后面全错 |
| 13 | `DATETIME` 当布尔值用（`cart_time and pay_time`） | 逻辑错 |
| 14 | 只判断「有没有值」，没判断「谁先谁后」 | 口径丢了，还不报错 |
| 15 | 一次写完四层再跑，不验证行数 | 越写越乱，最后重写 |
| 16 | 转化率 > 100% 还以为是数据问题 | 分子分母不同集合 |
| 17 | 最外层漏 `order by`（第 3 次） | 顺序不保证 |
| 18 | 直接 `group by user_id, channel` | 一人被拆成多行，转化凭空消失 |
| 19 | `lag` 忘了 `partition by` 新维度 | 跨组串号，实测出现 200% |
| 20 | 以为 `0/0` 会报错 | MySQL 静默返回 NULL |
| 21 | 用差值法做会话划分 | 前提（间隔恒定）不存在 |
| 22 | 打标时漏了 `gap is null` 那一支 | 每个用户的第一个会话丢失 |
| 23 | `sum(gap)` 算时长 | 每段截断一次，误差累积 |
| 24 | `max(session_no)` 当会话数 | 加 `where` 过滤后多出几个，不报错 |
| 25 | 最外层漏 `order by`（累计第 5 次） | 顺序不保证，且今天结果肉眼可见是乱的 |
| 26 | `date_format` 用 `%y` | 输出 `26-11` 而非 `2026-11`；`%Y` 四位、`%i` 才是分钟 |
| 27 | 用「秒数 ÷ 86400」判「N 天内」 | 与自然日口径不同；`2592000` 是魔数，三个月后没人看得懂 |
| 28 | 百分比忘乘 100（第 4 次） | 输出 `0.7143` 而非 `71.43` |
| 29 | `select distinct ... group by` 同时写 | `distinct` 完全多余，说明没想清在做去重还是分组 |
| 30 | 最外层漏 `order by`（累计第 6 次） | 10 月那行跑到最后，肉眼可见 |

### 交卷检查清单（本轮补充）

- [ ] 题面要求的**每一列**都输出了？（`users` 列漏过一次）
- [ ] 最外层有 `ORDER BY`？**把 `order by` 先敲下去，再回头写中间部分。**
- [ ] 百分比乘了 100？
- [ ] 每个子查询的输出列清单，外层用到的列都在里面？
- [ ] 分层的每一层都单独跑过，行数对吗？
- [ ] 数个数用的是 `count(*)` 而不是 `max(编号)`？
- [ ] `date_format` 的 `%Y`（四位年）和 `%i`（分钟）没写错？
- [ ] 「N 天内」用的是 `datediff` 还是精确秒数？**口径说清楚了吗？**

---

## 九、附：日期语义的两种口径

做首单时效（TTFO）时暴露的一个概念点，值得单独记：

```sql
-- 自然日口径：跨了几个日期边界
datediff('2026-11-02 01:00', '2026-11-01 23:00')   -- 1

-- 精确时长口径：实际过了多久
timestampdiff(hour, '2026-11-01 23:00', '2026-11-02 01:00')  -- 2 小时 = 0.08 天
```

**注册 `11-01 23:00`、首单 `11-02 01:00`：自然日算「第 1 天」，精确时长算「2 小时」。**

业务上说「注册后 30 天内」，八成指自然日。所以：

```sql
datediff(first_time, register_time) <= 30
-- 或索引友好写法
o.order_time <= date_add(u.register_time, interval 30 day)
```

**参数顺序相反，都容易写反：`datediff(大, 小)`、`timestampdiff(单位, 小, 大)`。**

边界必须表态：第 30 天整算不算「30 天内」？`<= 30` 和 `< 30` 差一个人，选了就得说出来。

---

## 十、待学

- 留存与漏斗结合：**cohort 漏斗**（同一批新用户走完四步的比例）
- 会话内路径分析：一个会话里用户的页面跳转序列（`group_concat` 或字符串聚合）
- 漏斗可视化在 BI 里的实现（通常不用 SQL 出图，SQL 只出数）
- 数仓分层：ODS / DWD / DWS，把今天这种长 SQL 拆成可复用的中间表

---

## 十一、一句话总结

> 漏斗不是「数四次人头」，是「一条按时间排好序的路」；会话不是「连续登录」，是「超过阈值就断开」。
> **先认特征，再选范式；口径先定，再动手；四层分开跑，别一次写完。**
