# Day 5 · CTE、层级边界、连续性判断

> 2026-11-30 · LC 184 / 185（CTE 重写）· 1204 · 626 · 1084 · 197 · 180 · 601

---

## 〇、今天的主线不是新语法，是「层级」

今天学的 CTE 只是一层语法糖。**真正贯穿全天、并且反复踩到的是同一个东西：SQL 的每一层都是封闭的。**

- 1204：CTE 里没 `select` 出 `turn` → 外层 `Unknown column 'turn'`
- 626：`max(id)` 和普通列写在同一层 → 报错；放进子查询 → 正常

**报错先看层级，再看语法。** 大部分「逻辑明明对却报错」的 SQL，都是东西放错了层。

---

## 一、CTE：`WITH 名字 AS (子查询)`

### 四个要点

```sql
WITH 名字 AS (
    SELECT ...
)
SELECT * FROM 名字;
```

1. **`WITH` 放在整条语句最前面**，然后才是 `SELECT`
2. **多个 CTE 用逗号隔开**，后面的可以引用前面的：

   ```sql
   WITH a AS (SELECT ...),
        b AS (SELECT ... FROM a)
   SELECT * FROM b;
   ```
   **派生表做不到这件事**，只能一层层往里套；CTE 可以平铺。
3. **作用域只到紧跟的那一条 SELECT**
4. **逻辑上和派生表完全等价**，改的只是「写在哪」和「读的顺序」

### 它解决的唯一问题：读不动

```sql
-- 派生表版：要从中间往里钻
select t.Department, t.Employee, t.Salary
from ( select ..., rank() over (...) rn from Employee e join Department d on ... ) t
where rn = 1;

-- CTE 版：从上往下读
with ranked as (
    select ..., rank() over (...) as rn from Employee e join Department d on ...
)
select Department, Employee, Salary from ranked where rn = 1;
```

**逻辑一行没变。** 所以判断标准只有一条：嵌套超过两层，或者中间结果要用两次，才上 CTE；一层能写完的硬套 CTE，是给自己加行数。

### CTE 是封闭结果集

**外面只能看到它 `select` 出来的列。** 里面算了但没 select 的列，在外面就是不存在。

```sql
-- ❌ turn 没有出口
with temp as (select person_name, sum(weight) over (order by turn) as total from Queue)
select person_name from temp order by turn desc limit 1;
-- ERROR: Unknown column 'turn' in 'order by clause'
```

---

## 二、层级：聚合函数和普通列为什么不能同层

| 写法 | 结果 |
|---|---|
| `select max(id) from Seat` | ✅ 一个数 |
| `select id, max(id) from Seat` | ❌ 报错（或返回随机 id） |
| `select id, max(id) over () from Seat` | ✅ 每行贴一个值，不丢列 |
| `where id = (select max(id) from Seat)` | ✅ 子查询算出一个值，外层当常量用 |

**判断标准一句话：**

> **聚合函数和普通列在同一个 SELECT 里，冲突；聚合函数在子查询里，它只是返回了一个值。**

子查询是一个独立查询，它算出「最大 id 是 5」然后把 5 交出去；外层看到的是 `id = 5`，不是什么聚合函数。**分层就解开了矛盾。**

`COUNT`、`SUM`、`AVG`、`MIN` 全部同理，规则一模一样。

---

## 三、1204：累计列 = 把循环状态摊成一张表

题：电梯限重 1000，按 `turn` 顺序进人，最后能进去的是谁。

Python 里是一个循环：

```python
total = 0
for p in sorted_by_turn:
    if total + p.weight <= 1000: total += p.weight; last = p
    else: break
```

**SQL 没有 for 循环。** 它的办法是：把循环每一轮的 `total` 变量算成一列，贴回原表。

```sql
sum(weight) over (order by turn) as total
```

| turn | weight | total（含当前行） | 能进去 |
|---|---|---|---|
| 1 | 250 | 250 | ✅ |
| 2 | 175 | 425 | ✅ |
| 3 | 350 | 775 | ✅ |
| 4 | 400 | 1175 | ❌ |

于是「最后停在哪」变成了普通筛选：**能进去的 = `total <= 1000`，最后进去的 = 这些行里 `turn` 最大的那个。**

### 两个必须记住的点

**① 累计包含当前行。** `total <= 1000` 的含义是「这个人进去之后总重还没超」。写成 `total - weight <= 1000` 就变成「他前面的人进去了」，答案往前错一位。

**② 不需要「取回来」。** 这是今天最反 Python 直觉的一处。

- 用 `GROUP BY` + `MAX()` → 聚合把 `person_name` 丢了，只能拿着数字回原表匹配（184 的双条件 JOIN）
- 用窗口函数 → **原来的列一个都没少**，`person_name` 和 `total` 就在同一行

所以我当时的思路是「先算出 turn，再用 turn 去查 name」——**那是 Python 的索引思维**。SQL 里窗口函数把这两件事压在同一行，这一步根本不用做。

---

## 四、1084：限制条件放在哪，决定了查询有没有意义

题：找出**只在 2019 年春季（1/1–3/31）销售过**的产品。

### 正确写法

```sql
select p.product_id, p.product_name
from Product p
join Sales s on p.product_id = s.product_id
group by p.product_id, p.product_name
having min(s.sale_date) >= '2019-01-01'
   and max(s.sale_date) <  '2019-04-01';
```

`min` 管下界、`max` 管上界，两个都落在春季内 ⇔ **这个产品的全部记录都在春季内** ⇔ 只在春季卖过。

### 绝对不能加 `where sale_date between ...`

一旦加了过滤，`min` 和 `max` 就永远落在春季内，`having` 条件**恒成立**，答案是全表所有产品。

**「只在某个范围内发生过」这类题，判断必须建立在「看到全部记录」这个前提上。** 过滤会把这个前提毁掉，而且不报错。

### 一个错误的思路，值得记下来

用 `max(sale_date)` 单独判断「最后一次是不是在春季」——**不成立**。反例：某产品 1 月卖过、2 月也卖过、3 月没卖，`max` 落在 2 月，条件照样通过。

> **`max` 只能告诉你「最后一次在哪个月」，告诉不了你「一共有哪几个月」。** 中间的信息被聚合掉了。

---

## 五、197 / 180：连续性的两种解法

### LAG 只管「上一行」，不管「相邻」

| | 保证什么 |
|---|---|
| `LAG()` | 上一**行**（按 ORDER BY 排出来的上一行） |
| 自连接 `on b.id = a.id - 1` | 上一**个 id**（差 1 的行，不存在就 NULL） |

数据一旦断档，两者就分道扬镳：

```
01-01  10
01-02  12
01-05  20    ← LAG 拿到的是 01-02 的 12，中间缺的三天被无声跳过
```

**LAG 版必须补一句校验：**

```sql
lag(Temperature) over (order by recordDate) as pre_temp,
lag(recordDate)  over (order by recordDate) as pre_date
...
where Temperature > pre_temp
  and datediff(recordDate, pre_date) = 1
```

`datediff(大, 小)` 返回相差天数，`= 1` 就是「紧挨着」。

### 自连接把关系写进连接条件，不会漏

```sql
-- 197：今天 vs 昨天
from Weather a
join Weather b on a.recordDate = date_add(b.recordDate, interval 1 day)
where a.Temperature > b.Temperature;

-- 180：连续三次出现
select distinct l1.num as ConsecutiveNums
from Logs l1
join Logs l2 on l2.id = l1.id + 1
join Logs l3 on l3.id = l2.id + 1
where l1.num = l2.num and l2.num = l3.num;
```

**`on` 里的 `+ 1` 就是「紧挨着」的定义，一句额外校验都不用写。** 这是自连接在这类题上最漂亮的地方。

### 怎么选

| | 自连接 | 窗口函数 + 校验 |
|---|---|---|
| 可读性 | **好**，关系写在 `on` 里 | 一般，要多写一列 `lag` |
| 性能 | 差，N 张表 = N-1 层嵌套循环 | **好**，扫一遍表 |
| 扩展到「连续 10 次」 | 要写 10 张表 | 9 个 `lag` |

**面试答自连接，生产用窗口函数。** 两者都要会，因为面试官问的就是「还有什么写法」。

---

## 六、601：连续段识别（今天最重要的一节）

题：找出连续 3 天及以上、每天人数 ≥ 100 的所有记录行。

### 先说错误做法：枚举 a 的位置

我一开始写的是五表自连接，让 a 分别处在「连续段的起点」和「终点」：

```sql
join Stadium b on a.id = b.id - 1   -- a+1
join Stadium c on a.id = c.id - 2   -- a+2
join Stadium d on a.id = d.id + 1   -- a-1
join Stadium e on a.id = e.id + 2   -- a-2
```

**漏了第三种情况：a 在正中间。**

拿 `1,2,3` 三天都达标、`0` 和 `4` 不达标来验：

| a | (a, a+1, a+2) | (a, a-1, a-2) | 结果 |
|---|---|---|---|
| 1 | 1,2,3 ✅ | 1,0,-1 ✗ | 选中 |
| **2** | 2,3,**4** ✗ | 2,1,**0** ✗ | **漏掉** |
| 3 | 3,4,5 ✗ | 3,2,1 ✅ | 选中 |

**「枚举位置」这类写法必然漏中间态**，因为位置是无限的，你只能想到几个写几个。

### 正确做法：用「差值」给连续段编号

原理一句话：

> **连续递增的 id 减去连续递增的行号，差值恒定。断一次档，差值就变一次。**

| id | row_number() | id - rn |
|---|---|---|
| 5 | 1 | **4** |
| 6 | 2 | **4** |
| 7 | 3 | **4** |
| 9 | 4 | **5** |
| 10 | 5 | **5** |

前三行差值都是 4 → 同一段；遇到 9 时差值跳到 5 → 新段开始。

**注意不是「两者都在变」，而是「两者增长节奏一致」**：行号永远 +1，id 一旦跳号，差就不动了。**判定依据是差有没有变。**

### 完整代码

```sql
with t as (
    select id, visit_date, people,
           id - row_number() over (order by id) as grp
    from Stadium
    where people >= 100          -- ← 必须在算 row_number 之前
)
select id, visit_date, people
from t
where grp in (
    select grp from t group by grp having count(*) >= 3
)
order by visit_date;
```

### 三个必须记住的点

**① `where people >= 100` 必须在 CTE 里、在 `row_number()` 之前。**

放到外层过滤，行号就是在**全表**上排的，断档不算断档，1 到 7 会连成一整段，答案是全表。

**和 1084 是同一个道理：过滤的位置决定了后面所有计算的语义。**

**② `grp` 要查两次，所以 CTE 在这里第一次真正必要。**

不是「读着舒服」，是「不用它就得把整段子查询写两遍」。今天学了 CTE，这是它第一次派上真用场。

**③ 筛 `grp` 不是「用值取回行」。**

外层 `select id, visit_date, people from t where grp in (...)`，**行本来就在，`grp` 只是那行上的一个标记**，筛标记，行跟着一起出来。CTE 里 `select` 保留了所有需要的列，不存在「取回」。

（对比：184 的 `max(salary)` 把员工名丢了，才必须拿数字回原表双条件匹配。**丢列只发生在 GROUP BY，窗口函数和 CTE 都不丢。**）

### 这个方法的真正优势

| | 五表自连接 | 差值法 |
|---|---|---|
| 支持「连续 N 次」 | N 张表，N=30 就写不出来 | **一行不改** |
| 支持「3 行以上的任意长度」 | ❌ | ✅ |
| 性能 | 四层嵌套循环 | 扫一遍 |

**它识别的不是「连续三次」，是「连续段」这个结构本身。** 所以「连续 7 天」和「连续 30 天」代码完全一样。

### 通用模板（背下来）

> **`某个递增序列 - row_number() OVER (ORDER BY 它)` 相同的行 = 连续的一段。**

明天做「连续登录 N 天」，把 `id` 换成日期即可，但日期不能直接减整数 —— 这是明天要解决的第一个问题。

---

## 七、`distinct` 还是 `group by`：这是意图问题

```sql
select distinct num ...            -- 我只要去重
select num ... group by num        -- 我要分组做聚合
```

两者在 MySQL 里性能基本一致（优化器走同一套逻辑），**差别在读代码的人怎么理解你**。

`group by` 而 `select` 里没有任何聚合函数 → 读者第一反应是「他是不是漏了 `count`」，要往下看两行才明白你只想合并重复行。**`distinct` 一句话把意图说完。**

---

## 八、今天踩的坑（11 个）

| # | 坑 | 后果 | 性质 |
|---|---|---|---|
| 1 | CTE 里 `select` 是空的 | 语法错误 | 报错 |
| 2 | CTE 里没 select `turn`，外层却引用 | `Unknown column` | 报错 |
| 3 | 想用 `max(sale_date)` 判断「只在某月卖过」 | 判断不成立 | **静默** |
| 4 | 1084 想先 `where sale_date` 过滤再判断 | `having` 恒成立 | **静默** |
| 5 | `HAVING` / `GROUP BY` 漏 `product_name` | 靠函数依赖侥幸通过 | **静默** |
| 6 | 180 里 `log()` 写成 `lag()` | `LOG is not a window function` | 报错 |
| 7 | 180 只判值相等、不判 id 相邻 | 数据断档就错 | **静默** |
| 8 | 180 没去重（`1,1,1,1` 出三行） | 判题失败 | **静默** |
| 9 | `partition by b.name` 用名字当分区键 | 同名部门合并 | **静默** |
| 10 | 601 五表自连接只覆盖首尾，漏中间行 | 结果少一行，`distinct` 救不回来 | **静默** |
| 11 | 601 若把 `where` 放到 CTE 外 | 行号在全表排，整表连成一段 | **静默** |

**11 个坑里 8 个不报错。** 这个比例就是数据开发的日常。

---

## 九、今日复盘

### 六问自答（凭记忆，不翻代码）

| 问题 | 回答 | 判定 |
|---|---|---|
| CTE 和派生表逻辑上有区别吗 | 没有区别，只增强可读性 | ✅ |
| `max(id)` 同层报错、子查询没事 | 聚合性与分散数据同层自相矛盾，分层相当于复制出一列 | ✅ 准确 |
| 1204 累计列解决什么 | 每个人相继上车时车上的总重量 | ✅ 准确 |
| LAG 为什么不够、自连接为什么够 | LAG 找上一**行**，自连接保证连续性 | ⚠️ 「上一列」应为「上一行」 |
| 为什么不能先 `where` 再判断 | 「数据被截断，从而失去意义」 | ⚠️ 方向对，但要说到「条件恒成立」 |
| 最危险的是哪种错 | 没报错的，因为它说明方法和思路出了问题，只在真正计算时才暴露 | ✅ 这是今天最好的一答 |

### 两处要修

**① 「上一列」→「上一行」。** `LAG` 是纵向看，同一列的前一行，不是左边一列。`LEAD` 同理往后看。说错这个词，面试时说出口就是硬伤。

**② 「数据被截断」→「判断的前提被毁掉」。** 加 `where` 之后数据确实少了，但真正的问题不是少了，而是：

> **`min`/`max` 计算的范围被限制在春季内，于是「是否在春季内」这个判断失去了信息，条件恒成立，所有产品都被选中。**

区别在于：前者听起来像「结果不完整」，后者才是「**逻辑上不可能出错的条件，等于没写**」。面试要答后面这句。

### 今天的真实评价

- 题量：**7 道**（184/185 重写、1204、626、1084、197、180、601，其中 3 道中等、1 道困难）
- 一次过：3 道
- 状态：**比昨天好**。上午连续两次自己发现代码的问题（197 的 LAG 断档、1084 的 max 局限），这不是运气，是真的在想。

**最值钱的一次：13:23 你自己指出「LAG 取的是上一条数据，日期不连续就出错」。** 那是今天第一次你在我说之前发现了问题——**这个能力比做对五道题重要**，它是面试时 debug 别人 SQL 的底子。

**第二次是 14:43 之后：601 那版五表自连接，你自己觉得「没什么问题」，是被追问「a 在中间怎么办」才发现的。** 两次的差别要看清：第一次是主动怀疑，第二次是等着被问。**真正的能力是第一种。**

**最不改的一次：`partition by b.name`。** 指出三次，改了两版代码、加了 CTE、换了排版，唯独这一处没动。

---

## 十、待学（更新）

1. **连续登录 N 天** —— 今天做到了「连续 3 行」。真正的面试题是「连续 N 天登录」，模板完全一样，但有一个坎：**日期不能直接减 `row_number()`，要先转成整数**（`to_days(date)` 或 `datediff(date, '1970-01-01')`）。
2. **窗口帧** `ROWS BETWEEN ... AND ...` —— 1204 里我拦住了没讲，它是 `LAST_VALUE()` 的前提，也决定累计的边界。
3. **`datediff` / `date_add` / `date_sub` / `interval`** —— 今天用了三个（`date_add`、`interval`、`datediff`），还差系统梳理一次。
4. **`row_number()` 前面加不加 `PARTITION BY` 的区别** —— 今天所有用法都是全表一段；加了 `partition by` 就变成「每组内部各自从 1 开始」，连续段会被组边界切断。**这个差别就是「同一用户连续登录」和「全站连续登录」的区别。**
