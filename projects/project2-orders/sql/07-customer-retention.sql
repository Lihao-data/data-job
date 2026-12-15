-- 07-customer-retention.sql
-- 对dwd_retail表进行初步清洗
-- quantity,price,stock_code暂时用不到,order_type也只要sale,排除掉cancel和adjust
with temp_01 as (
    select customer_id,country,count(*) as cnt
    from dwd_retail
    where order_type = 'sale' and customer_id is not null
    group by customer_id,country
    ),ranked as(
        select customer_id,country,
               row_number() over (partition by customer_id order by cnt desc,country ) as rn
        from temp_01
    ),country_pick as (
        select customer_id,country
        from ranked
        where rn = 1
), temp_02 as (
    -- 得到了一个用户的基本信息
    select customer_id,min(dt) as first_dt,max(dt)as last_dt,count(distinct invoice)as order_cnt,sum(quantity)as item_cnt,
           sum(amount) as gmv,count(distinct date_format(dt,'%Y-%m')) as active_month_cnt
    from dwd_retail
    where order_type = 'sale' and customer_id is not null
    group by customer_id
    ),temp_03 as (
    select a.customer_id,a.first_dt,a.last_dt,a.order_cnt,a.item_cnt,a.gmv as gmv,
           a.active_month_cnt,b.country
    from temp_02 a
    left join country_pick b on a.customer_id = b.customer_id
    ),temp_04 as (
        select *,
               case when order_cnt = 1 then '1'
                    when order_cnt = 2 then '2'
                    when order_cnt = 3 or order_cnt = 4 then '3-4'
                    when order_cnt >= 5 and order_cnt <= 9 then '5-9'
                    when order_cnt >= 10 then '10+' end as layer
        from temp_03
),temp_05 as (
    -- 统计不用购买次数的用户的特点
    select layer,count(*) as customer_cnt,round(100 * count(*)/sum(count(*)) over (),2) as customer_percent,
               sum(gmv) as gmv_total,round(100*sum(gmv)/sum(sum(gmv))over(),2) as gmv_percent,
               max(order_cnt) as order_cnt_max
    from temp_04
    group by layer
    order by order_cnt_max
),temp_06 as (
    -- 去重。别名必须叫 ym 而不是 dt：同层里 dt 是原列，重名会让「这到底是日期还是月份」没法一眼分清
    select distinct customer_id,date_format(dt,'%Y-%m') as ym
    from dwd_retail
    where order_type = 'sale' and customer_id is not null
    group by customer_id,ym
),temp_07 as (
    -- 获取首月
    select customer_id,min(ym) as first_ym
    from temp_06
    group by customer_id
),cohort as (
        -- replace去掉日期中间的-,然后再相减,这样我们
        select a.customer_id,a.ym,b.first_ym,
               period_diff(replace(a.ym,'-',''), replace(b.first_ym,'-','')) as n
        from temp_06 a
        join temp_07 b on a.customer_id = b.customer_id
),cohort_02 as (
    select first_ym as cohort,ym,count(*) as customer_cnt,n
    from cohort
    group by first_ym,ym,n
),cohort_03 as (
    -- 这里max的使用很关键,成功解决了聚合数据中取数据的问题
    select cohort,max(case when n= 0 then customer_cnt end) as size,
           round(100* max(case when n= 0 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m0,
           round(100* max(case when n= 1 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m1,
           round(100* max(case when n= 2 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m2,
           round(100* max(case when n= 3 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m3,
           round(100* max(case when n= 4 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m4,
           round(100* max(case when n= 5 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m5,
           round(100* max(case when n= 6 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m6,
           round(100* max(case when n= 7 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m7,
           round(100* max(case when n= 8 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m8,
           round(100* max(case when n= 9 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m9,
           round(100* max(case when n= 10 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m10,
           round(100* max(case when n= 11 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m11,
           round(100* max(case when n= 12 then customer_cnt end) /max(case when n= 0 then customer_cnt end),2)as m12
    from cohort_02
    group by cohort
) ,RFM as (
    select customer_id,gmv,
           case when datediff('2011-12-09', last_dt) <= 30 then 5
                when datediff('2011-12-09', last_dt) <= 90 then 4
                when datediff('2011-12-09', last_dt) <= 180 then 3
                when datediff('2011-12-09', last_dt) <= 270  then 2
                when  datediff('2011-12-09', last_dt) > 270 then 1
            end as R_score,
           case when order_cnt = 1 then 1
                    when order_cnt = 2 then 2
                    when order_cnt = 3 or order_cnt = 4 then 3
                    when order_cnt >= 5 and order_cnt <= 9 then 4
                    when order_cnt >= 10 then 5
               end as F_score,
           case when gmv <= 248.61 then 1
               when  gmv <= 487.02 then 2
               when gmv <= 932.97 then 3
               when  gmv <= 2054.36 then 4
               when gmv > 2054.36 then 5
               end as M_score
    from temp_02
)
-- ===========================================================================
-- 五段共用一条 WITH 链，而 MySQL 里 WITH 后面只能跟一条 SELECT，
-- 所以一次只输出一段。默认输出第五段 RFM。
--
-- 要看别的段，把下面的 `from RFM` 换成对应 CTE，并把 select 列表一起换掉：
--   第一段 客户宽表  -> temp_03    (customer_id, first_dt, last_dt,
--                                   order_cnt, item_cnt, gmv, active_month_cnt, country)
--   第二段 复购分层  -> temp_05    (layer, customer_cnt, customer_percent,
--                                   gmv_total, gmv_percent, order_cnt_max)  已按箱升序排
--   第三段 cohort 表 -> cohort_02  (cohort, ym, customer_cnt, n)
--   第四段 留存矩阵  -> cohort_03  (cohort, size, m0 … m12)
-- ===========================================================================
select customer_id,R_score ,F_score ,M_score,gmv
from RFM
order by gmv desc
LIMIT 20