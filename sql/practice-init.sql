-- ============================================================
-- SQL 练习库初始化脚本
-- 用途：还原 Day 1–6 用到的练习表，便于本地跑 EXPLAIN 与验算
-- 执行：mysql -u root --port=3306 < sql/practice-init.sql
-- ============================================================

drop database if exists practice;
create database practice default charset utf8mb4 collate utf8mb4_0900_ai_ci;
use practice;

-- ---------- Day 6 · LC 550 次日留存 ----------
create table activity (
    player_id    int  not null,
    device_id    int  not null,
    event_date   date not null,
    games_played int  not null,
    primary key (player_id, event_date)
) engine=innodb;

insert into activity (player_id, device_id, event_date, games_played) values
(1, 2, '2016-03-01', 5),
(1, 2, '2016-03-02', 6),
(2, 3, '2017-06-25', 1),
(3, 1, '2016-03-02', 0),
(3, 4, '2018-07-03', 5);

-- ---------- Day 5–6 · 连续登录 / 7 日留存 ----------
create table login (
    user_id    int  not null,
    login_date date not null,
    primary key (user_id, login_date)
) engine=innodb;

insert into login (user_id, login_date) values
(1, '2026-11-01'), (1, '2026-11-02'), (1, '2026-11-08'), (1, '2026-11-09'),
(2, '2026-11-01'), (2, '2026-11-08'),
(3, '2026-11-03'), (3, '2026-11-10'),
(4, '2026-11-01'),
(5, '2026-11-05');

-- ---------- Day 6 · 帕累托累计占比 ----------
create table orders (
    order_id int           not null,
    dt       date          not null,
    amount   decimal(10,2) not null,
    primary key (order_id),
    key idx_dt (dt)
) engine=innodb;

insert into orders (order_id, dt, amount) values
(1, '2026-11-01', 120),
(2, '2026-11-01',  80),
(3, '2026-11-03', 200),
(4, '2026-11-05', 100),
(5, '2026-11-05',  60),
(6, '2026-11-08', 440);

-- ---------- Day 7 · 转化漏斗 ----------
create table user_event (
    user_id    int         not null,
    event_time datetime    not null,
    event      varchar(10) not null,
    primary key (user_id, event_time, event),
    key idx_event (event)
) engine=innodb;

insert into user_event (user_id, event_time, event) values
-- user 1：完整走完四步（顺序正确，间隔数小时）
(1, '2026-11-01 09:00:00', 'view'),
(1, '2026-11-01 09:05:00', 'cart'),
(1, '2026-11-01 09:10:00', 'order'),
(1, '2026-11-01 09:12:00', 'pay'),
-- user 2：只浏览、加购，没下单
(2, '2026-11-01 10:00:00', 'view'),
(2, '2026-11-01 10:03:00', 'cart'),
-- user 3：浏览后直接下单（跳过加购）
(3, '2026-11-01 11:00:00', 'view'),
(3, '2026-11-01 11:02:00', 'order'),
(3, '2026-11-01 11:03:00', 'pay'),
-- user 4：顺序错乱——先支付，当天晚上才浏览
(4, '2026-11-01 08:00:00', 'pay'),
(4, '2026-11-01 20:00:00', 'view'),
-- user 5：跨月用户——10 月浏览，11 月才下单
(5, '2026-10-20 15:00:00', 'view'),
(5, '2026-11-02 15:00:00', 'order'),
-- user 6：只浏览
(6, '2026-11-01 12:00:00', 'view'),
-- user 7：多次浏览，最后完整转化
(7, '2026-11-01 13:00:00', 'view'),
(7, '2026-11-01 15:00:00', 'view'),
(7, '2026-11-01 15:10:00', 'cart'),
(7, '2026-11-01 15:20:00', 'order'),
(7, '2026-11-01 15:25:00', 'pay');

select '--- 建库完成 ---' as msg;
select 'activity' as t, count(*) as rows_cnt from activity
union all select 'login',    count(*) from login
union all select 'orders',   count(*) from orders
union all select 'user_event', count(*) from user_event;
