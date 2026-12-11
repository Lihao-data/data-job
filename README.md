# 数据岗转型记录

2027 届 · 武汉大学 遥感科学与技术 · 目标：数据开发 / 数据分析

从 2026-11-27 起记录 SQL 与 Python 数据分析的学习过程，练习与项目都提交在这里。

> 每次写 SQL 前先过一遍：[交卷检查清单](CHECKLIST.md)

## 学习进度

| 周次 | 时间 | 内容 | 状态 |
|---|---|---|---|
| W1 | 11/27–12/03 | SQL 基础 | 完成 |
| W2 | 12/04–12/10 | 数仓建模 + pandas + 项目 1 + 项目 2 | 完成 |
| W3 | 12/11–12/17 | 项目 2 收尾 + 项目 3 | 进行中 |

## 笔记

每篇包含语法要点、踩坑记录和当日复盘。

### SQL 语法

- [Day 1 · SQL 基础](notes/sql-day1.md)
- [Day 2 · JOIN、UNION、CASE WHEN](notes/sql-day2.md)
- [Day 3 · 日期函数、留存率、文本函数](notes/sql-day3.md)
- [Day 4 · 窗口函数、取整行、索引失效](notes/sql-day4.md)
- [Day 5 · CTE、层级边界、连续段识别](notes/sql-day5.md)
- [Day 6 · 窗口帧、索引友好写法、留存分析](notes/sql-day6.md)
- [Day 7 · 转化漏斗、渠道归因、会话划分](notes/sql-day7.md)

### 项目实操日志

- [2026-12-04](notes/2026-12-04.md) / [12-05](notes/2026-12-05.md) / [12-06](notes/2026-12-06.md) —— 项目 1：漏斗、归因、ADS
- [2026-12-07](notes/2026-12-07.md) —— 项目 2：DWD、维表、品类映射、月度 Top5
- [2026-12-10](notes/2026-12-10.md) / [12-11](notes/2026-12-11.md) —— 项目 2 客户留存、RFM；项目 3 立项
- [pandas 补课](notes/pandas-day1.md) · [字段类型选择指南](docs/字段类型选择指南.pdf)

## SQL 脚本

可执行脚本，换机器按顺序跑即可还原练习环境。

| 文件 | 内容 |
|---|---|
| [sql/practice-init.sql](sql/practice-init.sql) | 建库 + 基础练习表（`activity` / `login` / `orders` / `user_event`） |
| [sql/funnel-channel.sql](sql/funnel-channel.sql) | 分渠道漏斗：首触归因 + 阶梯判定 + 除零处理 |
| [sql/session.sql](sql/session.sql) | 会话划分：30 分钟阈值 + 打标累积求和 |
| [sql/ttfo.sql](sql/ttfo.sql) | 首单时效：自然日口径 + 首单去重 + 边界表态 |

## 项目

- [x] [项目 1：用户行为数仓与渠道漏斗分析](projects/project1-dw/README.md) —— ODS/DWD/DWS/ADS 四层建模，首触/末触双侧归因对比
- [x] [项目 2：零售订单数仓与品类季节性](projects/project2-orders/README.md) —— 54 万行 → 53.6 万行去重落地，自建品类码表，纸品文具 32.5% 年销售额堆在 12 月 8 天
- [ ] 项目 3：[城市 NDVI 时序变化分析](projects/project3-ndvi/TASK-01-立项与数据管道.md) —— 武汉市 2016–2024，Sentinel-2 影像 → 区县×年分析表（进行中）
