-- 题目：LeetCode 0183 · 从不订购的客户
-- 练的是：left join + where筛选
-- 踩的坑：错了一次,一开始写的是'= null',在sql里应为is null
select a.name as Customers
from Customers as a
left join Orders as b
on a.id = b.customerId
where b.id is null
-- 验证点：左连接然后找null