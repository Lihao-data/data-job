-- 题目：LeetCode 0184 部门工资最高员工
-- 练的是：join
-- 踩的坑：逗号错一次
with t as (select departmentId ,max(salary) as max_s from Employee group by departmentId)
select b.name as Department,a.name as Employee,a.salary as Salary
from Employee as a
join Department b on a.departmentId = b.id
join t on a.departmentId = t.departmentId and a.salary = t.max_s
-- 验证点：是否能按照部门输出各部门的最高工资