# 严格漏斗（pandas 版），口径与 sql/funnel-strict.sql 一致
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("mysql+pymysql://root:@127.0.0.1:3306/practice?charset=utf8mb4")
df = pd.read_sql("select * from user_event", engine)
# 按 user_id 分行、event 摊成列、取每个 event 的最早时间（min）
t = df.pivot_table(index="user_id", columns="event",
                   values="event_time", aggfunc="min")

s1 = t[t["view"].notna()]                                    # 第一级：看过
s2 = s1[s1["cart"].notna() & (s1["cart"] > s1["view"])]      # 第二级：加购晚于浏览
s3 = s2[s2["order"].notna() & (s2["order"] > s2["cart"])]    #第三级: 下单晚于加购
s4 = s3[s3["pay"].notna() & (s3["pay"] > s3["order"])]    # 第四级:支付晚于下单
n = [len(s1), len(s2), len(s3), len(s4)]
print("绝对人数:", n)
print("整体转化率:", round(n[3] / len(t) * 100, 2), "%")
first = df.sort_values("event_time").groupby("user_id")["event"].first()
print(first)
print((first == "view").sum())





