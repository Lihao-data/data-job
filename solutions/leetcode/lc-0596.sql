-- 题目：LeetCode 0596 · 至少5名学生
-- 练的是：group by + having
-- 踩的坑：一次过
select class
from Courses
group by class
having count(student) >= 5
-- 验证点：无