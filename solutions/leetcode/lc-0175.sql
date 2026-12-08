-- 题目：LeetCode 0175 · 组合两个表
-- 练的是：两个表的连接
-- 踩的坑：一次过
select firstName,lastName,city,state
from Person as a
left join Address as b
on a.personId = b.personId
-- 验证点：关键在于有些缺少对应地址的用户,也应该保留,也就是使用left join保底,不会丢行
