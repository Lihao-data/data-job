-- ============================================================
-- 分渠道漏斗（首触归因）
-- 依赖：practice 库
-- 要点：
--   1. 渠道是「事件属性」→ 必须先压成「用户标签」，否则一人变多行
--   2. 阶梯判定：每步必须前置步都成立且时间递增
--   3. lag 必须 partition by ch，否则跨渠道串号
--   4. 除零用 nullif 兜住，0/0 返回 NULL 而不是报错
-- ============================================================

drop table if exists user_event_ch;
create table user_event_ch (
    user_id    int,
    event_time datetime,
    event      varchar(10),
    channel    varchar(20)
);

insert into user_event_ch values
(1,'2026-11-01 09:00:00','view','douyin'),
(1,'2026-11-01 09:05:00','cart','xiaohongshu'),
(1,'2026-11-01 09:10:00','order','douyin'),
(1,'2026-11-01 09:12:00','pay','douyin'),
(2,'2026-11-01 10:00:00','view','xiaohongshu'),
(2,'2026-11-01 10:03:00','cart','xiaohongshu'),
(3,'2026-11-01 11:00:00','view','xiaohongshu'),
(3,'2026-11-01 11:02:00','order','xiaohongshu'),
(3,'2026-11-01 11:03:00','pay','xiaohongshu'),
(4,'2026-11-01 08:00:00','pay','douyin'),
(4,'2026-11-01 20:00:00','view','douyin'),
(5,'2026-10-20 15:00:00','view','xiaohongshu'),
(5,'2026-11-02 15:00:00','order','xiaohongshu'),
(6,'2026-11-01 12:00:00','view','xiaohongshu'),
(7,'2026-11-01 13:00:00','view','douyin'),
(7,'2026-11-01 15:00:00','view','douyin'),
(7,'2026-11-01 15:10:00','cart','douyin'),
(7,'2026-11-01 15:20:00','order','douyin'),
(7,'2026-11-01 15:25:00','pay','douyin'),
(8,'2026-11-01 14:00:00','view','douyin'),
(8,'2026-11-01 14:05:00','cart','douyin'),
(8,'2026-11-01 14:10:00','order','xiaohongshu'),
(8,'2026-11-01 14:12:00','pay','xiaohongshu');


-- ------------------------------------------------------------
-- 主查询：严格漏斗 × 首触归因
-- ------------------------------------------------------------
with tagged as (
    -- 第 1 层：给每条事件打上「该用户首触的渠道」
    -- first_value + partition by user_id + order by event_time
    -- 换成 last_value 就是末触，但必须显式写完整窗口帧
    select user_id, event_time, event,
           first_value(channel) over (
               partition by user_id order by event_time
           ) as ch
    from user_event_ch
),
one_row as (
    -- 第 2 层：一人一行，四个时间（8 个用户 → 8 行）
    select user_id, ch,
           min(case when event = 'view'  then event_time end) as view_time,
           min(case when event = 'cart'  then event_time end) as cart_time,
           min(case when event = 'order' then event_time end) as order_time,
           min(case when event = 'pay'   then event_time end) as pay_time
    from tagged
    group by user_id, ch
),
flagged as (
    -- 第 3 层：阶梯判定，每人四个 0/1
    -- 前置条件必须重写，不能引用同层别名
    select user_id, ch,
           case when view_time is not null
                     and (pay_time is null or view_time < pay_time)
                then 1 else 0 end as is_view,
           case when view_time is not null
                     and (pay_time is null or view_time < pay_time)
                     and cart_time is not null and view_time < cart_time
                then 1 else 0 end as is_cart,
           case when view_time is not null
                     and (pay_time is null or view_time < pay_time)
                     and cart_time is not null and view_time < cart_time
                     and order_time is not null and cart_time < order_time
                then 1 else 0 end as is_order,
           case when view_time is not null
                     and (pay_time is null or view_time < pay_time)
                     and cart_time is not null and view_time < cart_time
                     and order_time is not null and cart_time < order_time
                     and pay_time is not null and order_time < pay_time
                then 1 else 0 end as is_pay
    from one_row
),
steps as (
    -- 第 4 层：横表转竖表，每段都要 group by ch
    select ch, 1 as step_no, 'view'  as step_name, sum(is_view)  as users from flagged group by ch
    union all
    select ch, 2, 'cart',  sum(is_cart)  from flagged group by ch
    union all
    select ch, 3, 'order', sum(is_order) from flagged group by ch
    union all
    select ch, 4, 'pay',   sum(is_pay)   from flagged group by ch
)
select ch, step_no, step_name, users,
       case when prev_users is null then 100.00
            else round(users * 100.0 / nullif(prev_users, 0), 2)
       end as conv_rate
from (
    -- 多套一层：同一个 select 里不能引用 lag 的别名
    select ch, step_no, step_name, users,
           lag(users) over (partition by ch order by step_no) as prev_users
    from steps
) x
order by ch, step_no;
