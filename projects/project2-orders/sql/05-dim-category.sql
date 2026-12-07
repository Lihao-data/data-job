
-- 2. 回填：非商品 → '非商品'，匹配到的 → 品类
update dim_product set category = '非商品' where is_product = 0;
update dim_product p
join (
    with temp as (
    select p.stock_code, p.product_name, a.category, a.keyword, a.priority
    from dim_product p
    join dim_category_rule a on p.product_name regexp a.pattern
    -- 利用建好的表进行筛选
),ranked as (
    select *,row_number() over (partition by stock_code order by priority desc,length(keyword) desc,keyword ) as rn
    from temp
)
    select stock_code,category
        from ranked
    where rn = 1 ) t
  on p.stock_code = t.stock_code
set p.category = t.category;

select category,count(*)
from dim_product
group by category
