-- 题目：LeetCode 0178 分数排名
-- 练的是：排名的三个函数,rank,dense_rank等
-- 踩的坑：一开始使用的是rank,其实应该使用dense_rank
select score , DENSE_RANK() over (order by score desc) as `rank`
from Scores
-- 验证点：排名是否按照要求,即两个人分数一样,排名也要一样