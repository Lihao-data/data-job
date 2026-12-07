-- 01-dwd-item.sql
-- Online Retail II dwd 层：建表 → 灌数 → 对账
-- ------------------------------------------------------------
-- dwd：数据仓库明细层
-- 粒度：一行 = 一个订单中的一条商品记录（已去重，同一笔交易只留一份）
-- 主键：不设主键，建三个索引。
-- 来源：D:\Develop\data-job\projects\project2-orders\data
-- ------------------------------------------------------------
use practice;
drop table if exists dwd_retail;
create table if not exists dwd_retail(
    invoice varchar(16) not null COMMENT '发票号,C开头是取消',
    stock_code varchar(32) not null COMMENT '商品编码',
    description varchar(128) null COMMENT'商品描述',
    quantity int not null COMMENT '数量,可为负,负数表示退货或者调货',
    invoice_time DATETIME not null COMMENT '日期时间',
    dt DATE not null COMMENT '分区日期',
    price decimal(12,4) not null COMMENT '单价',
    amount decimal(14,4) not null COMMENT 'quantity * price,派生列',
    customer_id bigint null COMMENT '顾客id,匿名订单为null',
    country varchar(64) not null COMMENT'国家属地',
    order_type	varchar(10) not null COMMENT 'sale / cancel / adjust',
    is_anonymous TINYINT NOT NULL COMMENT '1=无客户id',
    KEY idx_dt_stock (dt,order_type,stock_code) ,   -- 按日期+品类聚合
    KEY idx_invoice (invoice),            -- 按订单查
    KEY idx_customer (customer_id)       -- 按客户查

)engine=InnoDB default charset=utf8mb4 comment='用户购物事件流水';

insert into dwd_retail(invoice, stock_code, description, quantity, invoice_time,
                       dt, price, amount, customer_id, country, order_type, is_anonymous)
select invoice,stock_code,description,quantity, invoice_date ,DATE(invoice_date),
       price,quantity * price,customer_id,country,
       case when invoice like 'C%'  then 'cancel'
       when invoice like 'A%'       then 'adjust' -- 坏账冲销
       when quantity < 0 and price = 0 then 'adjust'   -- 报损、盘亏
       else 'sale' end,
       case when customer_id is null then 1 else 0 end

from (
    -- 去重
    select distinct invoice, stock_code, description, quantity,
                    invoice_date, price, customer_id, country
    from ods_retail
) d;

-- 对账块
select count(*) as 总行数
from dwd_retail;
select order_type, count(*) as 行数, sum(amount) as 金额
from dwd_retail group by order_type with rollup;



