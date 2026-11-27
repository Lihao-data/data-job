# Day 1 · SQL 基础

- `SELECT 列 FROM 表` —— 取哪几列
  例：SELECT device_id, university FROM user_profile;
- `WHERE 条件` —— 筛哪些行
  例：select device_id from user_profile where id < 3;
- `DISTINCT` —— 去重
  例：select distinct device_id from user_profile;
- `AS` —— 给列改名
  例：select device_id as a from user_profile;
- `LIMIT n` —— 只取前 n 条
  例：select device_id from user_profile limit 3;
- `BETWEEN a AND b` —— 区间，含两端
  例：select device_id from user_profile where id between 1 and 3
- `IS NULL` —— 判断空值（不能用 = NULL）
  例：select device_id from user_profile where id is null
