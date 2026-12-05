-- 层：ADS（应用层）
-- 粒度：一行 = 一个归因方式 × 一个归因渠道
-- 主键：(attr_type, channel)
-- 来源：dws_user_daily_event（用户日汇总，跨渠道跨日合并为一人一行）
--       join dws_user_attribution（首触 / 末触渠道）
-- 口径：第一级 = 该用户有浏览（不限先后）；后续每级要求时间严格晚于前一级
-- 归因：first = 首触（全部行为算给首次接触渠道）；last = 末触（算给最后一次）
-- 可重跑：drop + truncate + insert，执行 N 次结果一致
--
-- 为什么用一张表 + attr_type，而不是两张表：
--   两种归因的区别只有 channel 取哪一列，其余计算逻辑完全相同。
--   用一张表，将来加「线性归因」「位置归因」只加一个 attr_type 取值，不改表结构。
-- ------------------------------------------------------------

drop table if exists ads_funnel_channel;
create table ads_funnel_channel (
  attr_type        varchar(10) not null comment '归因方式：first=首触 / last=末触',
  channel          varchar(30) not null comment '归因渠道',
  view_users       int not null default 0 comment '浏览人数',
  cart_users       int not null default 0 comment '加购人数（晚于浏览）',
  order_users      int not null default 0 comment '下单人数（晚于加购）',
  pay_users        int not null default 0 comment '支付人数（晚于下单）',
  view_to_cart     decimal(5,2) null comment '浏览→加购 %，分母为 0 时留 NULL',
  cart_to_order    decimal(5,2) null comment '加购→下单 %',
  order_to_pay     decimal(5,2) null comment '下单→支付 %',
  overall_rate     decimal(5,2) null comment '整体转化率 %',
  primary key (attr_type, channel)
) engine=InnoDB default charset=utf8mb4 comment='渠道漏斗（首触 / 末触归因对比）';

truncate table ads_funnel_channel;

insert into ads_funnel_channel
  (attr_type, channel, view_users, cart_users, order_users, pay_users,
   view_to_cart, cart_to_order, order_to_pay, overall_rate)
with u as (
  -- 一人一行：跨渠道、跨日合并，取全局首次时间
  -- 这一步是「先归因后计算」的关键：时间必须跨渠道取，否则 user8 的
  -- 抖音浏览和小红书下单会被拆到两个渠道里，两边都不构成漏斗
  select user_id,
         sum(view_cnt)         as view_cnt,
         min(first_view_time)  as v,
         min(first_cart_time)  as c,
         min(first_order_time) as o,
         min(first_pay_time)   as p
  from dws_user_daily_event
  group by user_id
),
f as (
  -- 漏斗层级标记：每一级重写完整链条，保证集合嵌套（pay ⊆ order ⊆ cart ⊆ view）
  select user_id,
         case when view_cnt > 0                then 1 else 0 end as is_view,
         case when v < c                       then 1 else 0 end as is_cart,
         case when v < c and c < o             then 1 else 0 end as is_order,
         case when v < c and c < o and o < p   then 1 else 0 end as is_pay
  from u
),
g as (
  select f.user_id, f.is_view, f.is_cart, f.is_order, f.is_pay,
         a.first_channel, a.last_channel
  from f
  join dws_user_attribution a on f.user_id = a.user_id
)
select 'first' as attr_type,
       first_channel as channel,
       sum(is_view)  as view_users,
       sum(is_cart)  as cart_users,
       sum(is_order) as order_users,
       sum(is_pay)   as pay_users,
       round(sum(is_cart)  / nullif(sum(is_view),0)  * 100, 2) as view_to_cart,
       round(sum(is_order) / nullif(sum(is_cart),0)  * 100, 2) as cart_to_order,
       round(sum(is_pay)   / nullif(sum(is_order),0) * 100, 2) as order_to_pay,
       round(sum(is_pay)   / nullif(sum(is_view),0)  * 100, 2) as overall_rate
from g
group by first_channel
union all
select 'last',
       last_channel,
       sum(is_view),
       sum(is_cart),
       sum(is_order),
       sum(is_pay),
       round(sum(is_cart)  / nullif(sum(is_view),0)  * 100, 2),
       round(sum(is_order) / nullif(sum(is_cart),0)  * 100, 2),
       round(sum(is_pay)   / nullif(sum(is_order),0) * 100, 2),
       round(sum(is_pay)   / nullif(sum(is_view),0)  * 100, 2)
from g
group by last_channel;

-- ------------------------------------------------------------
-- 校验 1：每种归因方式的浏览人数加总必须 = 总用户数 8
--   小于 8 说明归因表漏人，大于 8 说明 join 放大了行数
-- ------------------------------------------------------------
select attr_type, sum(view_users) as view_total, sum(pay_users) as pay_total
from ads_funnel_channel
group by attr_type;

-- 校验 2：首触 / 末触并排对照
-- ------------------------------------------------------------
select attr_type, channel, view_users, cart_users, order_users, pay_users, overall_rate
from ads_funnel_channel
order by attr_type, channel;
