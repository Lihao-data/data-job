-- ============================================================
-- 首单时效（TTFO - time to first order）
-- 业务问题：每批注册用户，多少人在注册后 30 天内下了首单
-- 环境：MySQL 8.0.44
-- 用法：mysql -u root -p practice < sql/ttfo.sql
-- 注意：表名用 reg_user / reg_order，避免与 practice-init.sql 的 orders 冲突
-- ============================================================

drop table if exists reg_user;
drop table if exists reg_order;

create table reg_user (
    user_id       int primary key,
    register_time datetime not null
);

create table reg_order (
    order_id   int primary key,
    user_id    int not null,
    order_time datetime not null,
    amount     int not null,
    key idx_user_time (user_id, order_time)
);

-- 10 个用户：11 月 7 人、12 月 2 人、10 月 1 人
insert into reg_user values
(1,'2026-11-01 09:00:00'),   -- 当天 10:00 下单，0 天
(2,'2026-11-01 21:00:00'),   -- 14 天
(3,'2026-11-05 10:00:00'),   -- 正好 30 天（边界）
(4,'2026-11-10 10:00:00'),   -- 31 天（超出）
(5,'2026-11-20 10:00:00'),   -- 5 天
(6,'2026-11-30 22:00:00'),   -- 次日 01:00，跨月但只隔 3 小时
(7,'2026-12-01 08:00:00'),   -- 当天 12:00，0 天
(8,'2026-12-01 09:00:00'),   -- 从未下单
(9,'2026-10-30 10:00:00'),   -- 1 天
(10,'2026-11-15 10:00:00');  -- 1 天

-- user 1 有两笔，用来验证「必须取首单」
insert into reg_order values
(101,1,'2026-11-01 10:00:00',100),
(102,1,'2026-11-20 10:00:00',200),
(103,2,'2026-11-15 10:00:00',100),
(104,3,'2026-12-05 10:00:00',100),
(105,4,'2026-12-11 10:00:00',100),
(106,5,'2026-11-25 10:00:00',100),
(107,6,'2026-12-01 01:00:00',100),
(108,7,'2026-12-01 12:00:00',100),
(109,9,'2026-10-31 10:00:00',100),
(110,10,'2026-11-16 10:00:00',100);


-- ------------------------------------------------------------
-- 主查询
-- 口径：自然日（datediff），30 天含第 30 天，即 <= 30
-- 预期：
--   2026-10  1  1  100.00
--   2026-11  7  6   85.71
--   2026-12  2  1   50.00
-- ------------------------------------------------------------
with f as (
    select u.user_id,
           u.register_time,
           date_format(u.register_time, '%Y-%m') as reg_month,
           min(o.order_time) as first_time
    from reg_user u
    left join reg_order o on o.user_id = u.user_id
    group by u.user_id, u.register_time
)
select reg_month,
       count(distinct user_id) as new_users,
       count(distinct case when datediff(first_time, register_time) <= 30 then user_id end) as order_users,
       round(count(distinct case when datediff(first_time, register_time) <= 30 then user_id end) * 100.0
             / count(distinct user_id), 2) as rate_30d
from f
group by reg_month
order by reg_month;


-- ------------------------------------------------------------
-- 每人明细（调试 / 校验用）
-- ------------------------------------------------------------
-- select user_id, register_time, first_time,
--        datediff(first_time, register_time) as days
-- from f order by user_id;
