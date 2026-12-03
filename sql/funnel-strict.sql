-- 严格漏斗（口径：第一步 = 有过 view，不限先后；后续每步时间严格晚于前一步）
-- 结果：7 -> 3 -> 2 -> 2
-- 第一层用于行转列，得到每个用户每个动作的最早时间
with t as (
    select user_id,
    min(case when event = 'view'  then event_time end) as view_time,
    min(case when event = 'cart'  then event_time end) as cart_time,
    min(case when event = 'order' then event_time end) as order_time,
    min(case when event = 'pay'   then event_time end) as pay_time
    from user_event
        group by user_id
),temp as (
    select user_id,
           case when view_time is not null then 1 else 0 end as is_view,
           case when cart_time is not null and view_time < cart_time then 1
           else 0 end as is_cart,
           case when order_time is not null
               and view_time < cart_time
               and cart_time < order_time
               then 1 else 0 end as is_order,
           case when pay_time is not null
               and view_time < cart_time
               and cart_time < order_time
               and order_time < pay_time
     then 1 else 0 end as is_pay
           from t
    )
select *
from temp