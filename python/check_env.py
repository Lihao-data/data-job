"""环境自检：确认 pandas / openpyxl / MySQL 连接都可用。"""
import sys
import pandas as pd
from sqlalchemy import create_engine

print(f"python  {sys.version.split()[0]}")
print(f"pandas  {pd.__version__}")

# 1) 纯内存操作
df = pd.DataFrame({
    "user_id": [1, 1, 2, 2, 3],
    "event": ["view", "cart", "view", "cart", "view"],
})
print("\n[1] groupby 去重计数")
print(df.groupby("event")["user_id"].nunique().to_string())

# 2) 从 MySQL 读表
engine = create_engine("mysql+pymysql://root@127.0.0.1:3306/practice?charset=utf8mb4")
ue = pd.read_sql("select * from user_event", engine)
print(f"\n[2] 读到 user_event: {ue.shape[0]} 行 x {ue.shape[1]} 列")
print(ue.head(4).to_string(index=False))

# 3) 复现今天的漏斗第 2 层：一人一行，四个时间
pivot = ue.pivot_table(
    index="user_id", columns="event", values="event_time", aggfunc="min"
)
print("\n[3] 行转列（等价于 min(case when ...) 四次）")
print(pivot.to_string())
