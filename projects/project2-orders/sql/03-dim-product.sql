-- 粒度：一行 = 一个 stock_code
-- 主键：stock_code
-- 行数：3,958
-- 表:货物明细,维表
use practice;
drop table if exists dim_product;
create table if not exists dim_product(
    stock_code varchar(32) not null COMMENT '主键',
    product_name varchar(128) not null COMMENT '众数描述,不可为空',
    variant_cnt int null COMMENT '一个码下有几种',
    is_product tinyint not null COMMENT 'stock_code是五位纯数字即为1',
    first_dt DATE not null COMMENT '首次日期',
    last_dt DATE not null COMMENT '最后日期',
    category varchar(32) not null default '未分类' COMMENT '品类，05 回填',
    primary key (stock_code) -- '以货物号为主键'
)engine=InnoDB default charset=utf8mb4 comment='货物明细,商品名取description众数';

insert into dim_product(stock_code, product_name, variant_cnt, is_product, first_dt, last_dt)
with base as (
    select stock_code, description, count(*) as cnt
    from dwd_retail
    where description is not null  -- 去除掉空值,但注意为保证数据完整,要再拿一份码号去左连接
    group by stock_code, description
),ranked as (
    select stock_code, description, cnt,
           row_number() over (partition by stock_code
                              order by cnt desc,length(description) desc,description) as rn
    from base
),name_pick as (
    -- 这里是筛选出众数
    select stock_code, description as product_name
    from ranked where rn = 1
),span as (
    -- 这里可以获取完整码值,同时获取首日与末日
    select stock_code, min(dt) as first_dt, max(dt) as last_dt,
           count(distinct description) as variant_cnt
    from dwd_retail group by stock_code
)
-- 由于product_name不能为空,但是数据又确实为空,则要专门排除
SELECT a.stock_code,coalesce(b.product_name, a.stock_code),a.variant_cnt,case when a.stock_code in ('POST','DOT','M','C2','D','S','BANK CHARGES','AMAZONFEE','CRUK','B')
          or a.stock_code like 'gift\_0001\_%'
     then 0 else 1 end
 ,a.first_dt,a.last_dt
from span a
left join name_pick b on a.stock_code=b.stock_code;


select count(*) as 总行数,sum(case when is_product = 1 then 1 else 0 end) as 商品码数,
       sum(case when product_name is null then 1 else 0 end) as 空名行数
from dim_product
