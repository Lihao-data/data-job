-- 层：ADS（应用层）
-- 粒度：一行 = 一个归因渠道（首触口径）
-- 主键：channel
-- 来源：dws_user_daily_event（用户日汇总，跨渠道跨日合并为一人一行）
--       join dws_user_attribution（首触渠道）
-- 口径：第一级 = 该用户有浏览（不限先后）；后续每级要求时间严格晚于前一级
-- 归因：首触 —— 用户全部行为算给 first_channel
-- 可重跑：drop + truncate + insert，每次执行结果一致
-- ------------------------------------------------------------

drop table if exists ads_funnel_channel_first;
create table ads_funnel_channel_first (
  channel          varchar(30) not null comment '归因渠道（首触）',
  view_users       int not null default 0 comment '浏览人数',
  cart_users       int not null default 0 comment '加购人数（晚于浏览）',
  order_users      int not null default 0 comment '下单人数（晚于加购）',
  pay_users        int not null default 0 comment '支付人数（晚于下单）',
  view_to_cart     decimal(5,2) null comment '浏览→加购 %，分母为 0 时留 NULL',
  cart_to_order    decimal(5,2) null comment '加购→下单 %',
  order_to_pay     decimal(5,2) null comment '下单→支付 %',
  overall_rate     decimal(5,2) null comment '整体转化率 %',
  primary key (channel)
) engine=InnoDB default charset=utf8mb4 comment='渠道漏斗（首触归因）';

truncate table ads_funnel_channel_first;

insert into ads_funnel_channel_first
  (channel, view_users, cart_users, order_users, pay_users,
   view_to_cart, cart_to_order, order_to_pay, overall_rate)
with u as (
  -- 一人一行：跨渠道、跨日合并，取全局首次时间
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
  -- 漏斗层级标记：每一级重写完整链条，保证集合嵌套
  select user_id,
         case when view_cnt > 0            then 1 else 0 end as is_view,
         case when v < c                   then 1 else 0 end as is_cart,
         case when v < c and c < o         then 1 else 0 end as is_order,
         case when v < c and c < o and o < p then 1 else 0 end as is_pay
  from u
)
select a.first_channel as channel,
       sum(f.is_view)  as view_users,
       sum(f.is_cart)  as cart_users,
       sum(f.is_order) as order_users,
       sum(f.is_pay)   as pay_users,
       round(sum(f.is_cart)  / nullif(sum(f.is_view),0)  * 100, 2) as view_to_cart,
       round(sum(f.is_order) / nullif(sum(f.is_cart),0)  * 100, 2) as cart_to_order,
       round(sum(f.is_pay)   / nullif(sum(f.is_order),0) * 100, 2) as order_to_pay,
       round(sum(f.is_pay)   / nullif(sum(f.is_view),0)  * 100, 2) as overall_rate
from f
join dws_user_attribution a on f.user_id = a.user_id
group by a.first_channel
order by a.first_channel;

-- 校验 1：每个用户只有一个归因渠道，各级人数加总必须 = 总用户数 8
select sum(view_users) as view_total, sum(pay_users) as pay_total
from ads_funnel_channel_first;

-- 校验 2：预期 douyin 4/3/3/3、xiaohongshu 4/1/0/0
select channel, view_users, cart_users, order_users, pay_users,
       view_to_cart, cart_to_order, order_to_pay, overall_rate
from ads_funnel_channel_first order by channel;
