-- 01-ods-load.sql
-- Online Retail II ODS 层：建表 → 灌数 → 对账
-- ------------------------------------------------------------
-- ODS：贴源层
-- 粒度：一行 = 一条原始购物事件记录
-- 主键：不设（原表无主键，ODS 不许加工）
-- 来源：D:\Develop\data-job\projects\project2-orders\data，原样搬运，不改字段名、不清洗、不去重
-- ------------------------------------------------------------
use practice;

drop table if exists ods_retail;
create table if not exists ods_retail(
    invoice varchar(16) not null COMMENT '发票号',
    stock_code varchar(32) not null COMMENT '商品编码',
    description varchar(128) null COMMENT'商品描述',
    quantity int not null COMMENT '数量',
    invoice_date DATETIME not null COMMENT '日期时间',
    price decimal(12,4) not null COMMENT '价格',
    customer_id bigint null COMMENT '顾客id',
    country varchar(64) not null COMMENT'国家属地'
)engine=InnoDB default charset=utf8mb4 comment='用户购物事件流水';

-- 灌数：csv → ods_retail
load data local infile 'D:/Develop/data-job/projects/project2-orders/data/retail_2010_2011.csv'
into table ods_retail
character set utf8mb4
-- 依靠,为字段分隔符,并去掉可能的",即列怎么切
fields terminated by ','
       optionally enclosed by '"'
-- 依靠转义符去识别一行的结尾,即行怎么切
lines terminated by '\r\n'
-- 跳过第一行表头
ignore 1 lines
-- 这里description和customer_id要单独处理,因为他会有''这样的空值而不是我们认为的null,需要单独处理
(invoice, stock_code, @description, quantity, invoice_date, price, @customer_id, country)
set description = nullif(@description, ''),  -- 也就是将其中的空值换为null
    customer_id = cast(nullif(@customer_id, '') as decimal(20,0));  -- 先将空值换为null,cast则是将原本的小数点去掉
-- 对账
select count(*) as 灌入行数 from ods_retail;
show warnings;