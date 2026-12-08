-- 题目：LeetCode 0620 有趣的电影
-- 练的是：where + order by +取余
-- 踩的坑：一次过
select id , movie, description , rating
from cinema
where id % 2 = 1 and not description = 'boring'
order by rating desc
-- 验证点：无