-- 题目：LeetCode 0182 · 查找重复的电子邮箱
-- 练的是：group by +having的使用
-- 踩的坑：一次过
select email as Email
from Person
group by email
having count(*) > 1
-- 验证点：关键在于having的使用