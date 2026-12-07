-- 粒度：一行 = 一个月份 × 一个品类（只含该月 Top5）
-- 行数：13 个月 × 5 = 65 行

with m as (
    -- 第一步：月 × 品类 的 GMV
    select date_format(d.dt,'%Y-%m') as ym, p.category as cate,
           sum(d.amount) as amt, count(*) as item_cnt
    from dwd_retail d join dim_product p on d.stock_code = p.stock_code
    -- 排除掉一些特殊的订单
    where d.order_type='sale'
      and p.is_product=1
      and p.category <> '未分类'      -- ① 不参与排名
    group by ym, cate
), r as (
    -- 第二步：每个月内部排名
    select *, row_number() over (partition by ym order by amt desc ,item_cnt) as rn
    from m
)
select ym, rn, cate, amt
from r where rn <= 5
order by ym, rn;
