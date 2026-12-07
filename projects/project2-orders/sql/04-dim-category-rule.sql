drop table if exists dim_category_rule;
create table dim_category_rule(
    keyword  varchar(32) not null COMMENT '关键词,给人看的',
    pattern  varchar(64) not null COMMENT '匹配模式,给SQL用的',
    category varchar(32) not null COMMENT '归到哪一类',
    priority int         not null COMMENT '越大越优先',
    primary key (keyword)
)engine=InnoDB default charset=utf8mb4 comment='品类规则码表,可增删改,不改SQL';
--
insert into dim_category_rule(keyword, pattern, category, priority) values
-- 灯饰
('T-LIGHT','\\bt-light','灯饰',10),        ('TEA LIGHT','\\btea ?light','灯饰',10),
('LANTERN','\\blantern','灯饰',10),        ('CANDLE HOLDER','candle holder','灯饰',11),
-- 香氛
('CANDLE','\\bcandle','香氛',10),          ('INCENSE','\\bincense','香氛',10),
('SCENTED','\\bscented','香氛',10),        ('POT POURRI','pot ?pourri','香氛',10),
-- 厨房餐具
('MUG','\\bmug','厨房餐具',10),            ('CUP','\\bcup\\b','厨房餐具',10),
('BOWL','\\bbowl','厨房餐具',10),          ('PLATE','\\bplate','厨房餐具',10),
('SPOON','\\bspoon','厨房餐具',10),        ('TEAPOT','\\btea ?pot','厨房餐具',10),
('CAKE','\\bcake','厨房餐具',10),
-- 布艺家纺
('TOWEL','\\btowel','布艺家纺',10),        ('CUSHION','\\bcushion','布艺家纺',10),
('APRON','\\bapron','布艺家纺',10),        ('BLANKET','\\bblanket','布艺家纺',10),
('RUNNER','\\brunner','布艺家纺',10),
-- 包袋
('BAG','\\bbag','包袋',10),                ('POUCH','\\bpouch','包袋',10),
('TOTE','\\btote','包袋',10),              ('SHOPPER','\\bshopper','包袋',10),
-- 纸品文具
('CARD','\\bcard\\b','纸品文具',10),       ('NOTEBOOK','\\bnotebook','纸品文具',10),
('STICKER','\\bsticker','纸品文具',10),    ('GIFT WRAP','gift ?wrap','纸品文具',10),
('PAPER','\\bpaper','纸品文具',10),
-- 墙面装饰
('SIGN','\\bsign\\b','墙面装饰',10),       ('FRAME','\\bframe','墙面装饰',10),
('MIRROR','\\bmirror','墙面装饰',10),      ('CLOCK','\\bclock','墙面装饰',10),
('PLAQUE','\\bplaque','墙面装饰',10),      ('PHOTO','\\bphoto','墙面装饰',10),
-- 首饰
('NECKLACE','\\bnecklace','首饰',10),      ('BRACELET','\\bbracelet','首饰',10),
('EARRING','\\bearring','首饰',10),        ('RING','\\bring','首饰',10),
('BROOCH','\\bbrooch','首饰',10),
-- 花园户外
('DOORMAT','\\bdoormat','花园户外',10),    ('UMBRELLA','\\bumbrella','花园户外',10),
('PARASOL','\\bparasol','花园户外',10),    ('GARDEN','\\bgarden','花园户外',10),
('PLANT','\\bplant','花园户外',10),
-- 节日装饰（具体物品，优先级 10）
('ORNAMENT','\\bornament','节日装饰',10),  ('GARLAND','\\bgarland','节日装饰',10),
('BUNTING','\\bbunting','节日装饰',10),    ('STOCKING','\\bstocking','节日装饰',10),
('ADVENT','\\badvent','节日装饰',10),
-- 收纳（优先级低于食材/家纺，避免抢走 "TEA TIN" 之类）
('BOX','\\bbox','收纳',5),                 ('JAR','\\bjar','收纳',5),
('TIN','\\btin\\b','收纳',5),              ('STORAGE','\\bstorage','收纳',5),
('BASKET','\\bbasket','收纳',5),
-- 兜底：只沾"圣诞"没沾具体品类的，才归节日装饰
('CHRISTMAS','\\bchristmas','节日装饰',1),
-- 第二轮：按销售额缺口补，不按商品数补
('NIGHT LIGHT','\\bnight ?lights?','灯饰',10),
('LIGHTS','\\blights','灯饰',10),
('HOT WATER BOTTLE','hot water bottle','布艺家纺',10),
('TEACUP','\\bteacup','厨房餐具',10),
('SAUCER','\\bsaucer','厨房餐具',10),
('MEMOBOARD','\\bmemoboard','墙面装饰',10),
('CHALKBOARD','\\bchalkboard','墙面装饰',10),
('BAKING','\\bbaking','厨房餐具',10),
('JAM MAKING','jam making','厨房餐具',10);
