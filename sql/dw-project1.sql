-- ============================================================
-- 项目 1：用户行为数仓（漏斗分析）
-- 数据源：practice.user_event_ch（23 行事件 / 8 个用户，事件级渠道）
-- 目标：支撑「按渠道拆漏斗」view -> cart -> order -> pay
-- 说明：user_event_ch 是 user_event 的超集（多 4 行 user_id=8），故以它为事实主体
-- ============================================================


-- ------------------------------------------------------------
-- ODS：贴源层
-- 粒度：一行 = 一条原始事件记录
-- 主键：不设（原表无主键，ODS 不许加工）
-- 来源：practice.user_event_ch，原样搬运，不改字段名、不清洗、不去重
-- ------------------------------------------------------------
drop table if exists ods_user_event;
create table ods_user_event (
  user_id    int         not null comment '用户 ID',
  event_time datetime    not null comment '事件发生时间',
  event      varchar(20) not null comment '事件类型 view/cart/order/pay',
  channel    varchar(30)     null comment '来源渠道 douyin/xiaohongshu'
) engine=InnoDB default charset=utf8mb4 comment='用户事件流水（贴源层）';

truncate table ods_user_event;
insert into ods_user_event (user_id, event_time, event, channel)
select user_id, event_time, event, channel
from practice.user_event_ch;

-- 校验：应为 23
select count(*) as ods_rows from ods_user_event;


-- ------------------------------------------------------------
-- DWD：明细层
-- 粒度：一行 = 一次用户行为事件（某用户在某时刻发生的一种行为）
-- 主键：(user_id, event_time, event)
-- 来源：ods_user_event，字段透传 + 新增分区字段 dt
-- 清洗规则：本数据集已核对——23 行无重复、无测试流量、event_time 无越界，故未做过滤
--           生产环境应在此层执行：按主键去重、剔除测试 user_id、剔除 event_time 超范围记录
-- 已知风险：同一用户同一秒重复触发同一事件会违反主键
-- ------------------------------------------------------------
drop table if exists dwd_user_event;
create table dwd_user_event (
  user_id    int         not null comment '用户 ID',
  event_time datetime    not null comment '事件发生时间',
  event      varchar(20) not null comment '事件类型 view/cart/order/pay',
  channel    varchar(30)     null comment '来源渠道 douyin/xiaohongshu',
  dt         date        not null comment '分区日期，取 event_time 的日期',
  primary key (user_id, event_time, event),
  key idx_dt_channel (dt, channel)
) engine=InnoDB default charset=utf8mb4 comment='用户事件明细（DWD）';

truncate table dwd_user_event;
insert into dwd_user_event (user_id, event_time, event, channel, dt)
select user_id, event_time, event, channel, date(event_time)
from ods_user_event;

-- 校验：应为 23
select count(*) as dwd_rows from dwd_user_event;


-- ------------------------------------------------------------
-- DWS：汇总层
-- 粒度：一行 = 一个用户在某一天某个渠道的行为汇总
-- 主键：(user_id, dt, channel)
-- 来源：dwd_user_event，按 user_id + dt + channel 聚合，4 类事件各出「次数」和「首次时间」
-- ------------------------------------------------------------
drop table if exists dws_user_daily_event;
create table dws_user_daily_event (
  user_id          int         not null comment '用户 ID',
  dt               date        not null comment '日期',
  channel          varchar(30) not null comment '渠道',
  view_cnt         int         not null default 0 comment '浏览次数',
  cart_cnt         int         not null default 0 comment '加购次数',
  order_cnt        int         not null default 0 comment '下单次数',
  pay_cnt          int         not null default 0 comment '支付次数',
  first_view_time  datetime        null comment '首次浏览时间',
  first_cart_time  datetime        null comment '首次加购时间',
  first_order_time datetime        null comment '首次下单时间',
  first_pay_time   datetime        null comment '首次支付时间',
  primary key (user_id, dt, channel)
) engine=InnoDB default charset=utf8mb4 comment='用户日行为汇总（DWS）';

truncate table dws_user_daily_event;
insert into dws_user_daily_event (user_id, dt, channel,
  view_cnt, cart_cnt, order_cnt, pay_cnt,
  first_view_time, first_cart_time, first_order_time, first_pay_time)
select user_id, dt, channel,
  sum(if(event='view',  1, 0)) as view_cnt,
  sum(if(event='cart',  1, 0)) as cart_cnt,
  sum(if(event='order', 1, 0)) as order_cnt,
  sum(if(event='pay',   1, 0)) as pay_cnt,
  min(if(event='view',  event_time, null)) as first_view_time,
  min(if(event='cart',  event_time, null)) as first_cart_time,
  min(if(event='order', event_time, null)) as first_order_time,
  min(if(event='pay',   event_time, null)) as first_pay_time
from dwd_user_event
group by user_id, dt, channel;

-- 校验 1：应为 11（8 用户 + user1/user8 双渠道 + user5 双日）
select count(*) as dws_rows from dws_user_daily_event;

-- 校验 2：total_events 必须等于 23，否则说明聚合漏了或 join 放大了
select sum(view_cnt + cart_cnt + order_cnt + pay_cnt) as total_events
from dws_user_daily_event;


-- ------------------------------------------------------------
-- ADS：应用层 —— 已拆到独立文件：sql/ads-funnel-channel-first.sql
-- 前置：需先做渠道归因（首触 / 末触），否则跨渠道用户的转化会被割裂
--   首触归 douyin：user 1, 4, 7, 8 = 4 人
--   末触归 douyin：user 1, 4, 7    = 3 人
--   差值 1 人 = user 8（抖音浏览加购、小红书下单支付）
-- ------------------------------------------------------------
