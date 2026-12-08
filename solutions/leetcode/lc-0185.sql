-- 题目：LeetCode 0185 部门工资前三员工
-- 练的是：首先依然是排名,第二就是建立单独的排名索引rn,方便筛选
-- 踩的坑：应为dense_rank
with temp as (
    select b.name as Department ,a.name as Employee,a.Salary as Salary,dense_rank() over (partition by b.name order by a.Salary desc) as rn
    from Employee a
    join Department b
    on a.departmentId = b.id
)
select temp.Department as Department,temp.Employee as Employee,temp.Salary as Salary
from temp
where rn <= 3
-- 验证点：是否能按照部门输出各部门的前三工资