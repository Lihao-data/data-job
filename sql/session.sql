-- ============================================================
-- 会话划分（session）
-- 业务定义：用户在 30 分钟内没有任何操作，视为会话结束；下一次操作开始新会话
-- 环境：MySQL 8.0.44
-- 用法：mysql -u root -p practice < sql/session.sql
-- ============================================================

drop table if exists user_visit;
create table user_visit (
    user_id    int,
    visit_time datetime
);

-- 15 行 / 6 个用户，专为暴露三个边界设计
insert into user_visit values
(1,'2026-11-01 09:00:00'),   -- gap 10  -> 同一会话
(1,'2026-11-01 09:10:00'),   -- gap 40  -> 新会话 2
(1,'2026-11-01 09:50:00'),   -- gap 40  -> 新会话 3
(1,'2026-11-01 10:30:00'),
(2,'2026-11-01 23:50:00'),   -- 跨零点，gap 20 -> 同一会话
(2,'2026-11-02 00:10:00'),
(3,'2026-11-01 14:00:00'),   -- 单条记录
(4,'2026-11-01 16:00:00'),   -- 同秒两条，gap 0 -> 同一会话，events = 2
(4,'2026-11-01 16:00:00'),
(5,'2026-11-01 20:00:00'),
(5,'2026-11-01 20:30:00'),   -- 恰好 30 分钟：本例按 > 30 判定 -> 合并
(5,'2026-11-01 21:01:00'),   -- gap 31 -> 新会话 2
(6,'2026-11-01 08:00:00'),   -- 连续三天各一次，每次都是独立会话
(6,'2026-11-02 08:00:00'),
(6,'2026-11-03 08:00:00');


-- ------------------------------------------------------------
-- 查询一：每个会话一行
-- 范式：打标 + 累积求和（不是差值法，间隔不恒定）
-- 预期：11 行
-- ------------------------------------------------------------
with t as (
    select user_id, visit_time,
           timestampdiff(minute,
               lag(visit_time) over (partition by user_id order by visit_time),
               visit_time) as gap
    from user_visit
),
flagged as (
    select user_id, visit_time,
           -- 每组第一行 gap 为 NULL，必须单独判，否则第一个会话丢失
           sum(case when gap is null or gap > 30 then 1 else 0 end)
               over (partition by user_id order by visit_time
                     rows between unbounded preceding and current row) as session_no
    from t
)
select user_id,
       session_no,
       min(visit_time) as start_time,
       max(visit_time) as end_time,
       timestampdiff(minute, min(visit_time), max(visit_time)) as duration_min,
       count(*) as events
from flagged
group by user_id, session_no
order by user_id, session_no;


-- ------------------------------------------------------------
-- 查询二：每用户会话数 + 平均会话时长
-- 预期：6 行，按 session_cnt 降序
-- 注意：数个数用 count(*)，不要用 max(session_no)
-- ------------------------------------------------------------
with t as (
    select user_id, visit_time,
           timestampdiff(minute,
               lag(visit_time) over (partition by user_id order by visit_time),
               visit_time) as gap
    from user_visit
),
flagged as (
    select user_id, visit_time,
           sum(case when gap is null or gap > 30 then 1 else 0 end)
               over (partition by user_id order by visit_time
                     rows between unbounded preceding and current row) as session_no
    from t
),
sess as (
    select user_id, session_no,
           timestampdiff(minute, min(visit_time), max(visit_time)) as duration_min
    from flagged
    group by user_id, session_no
)
select user_id,
       count(*) as session_cnt,
       round(avg(duration_min), 1) as avg_duration_min
from sess
group by user_id
order by session_cnt desc, user_id;
