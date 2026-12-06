import pandas as pd
from pathlib import Path
pd.set_option("display.max_columns", None)   # 不限制列数
pd.set_option("display.width", 200)          # 加宽终端，避免折行
FILE = r"D:\Develop\data-job\projects\project2-orders\data\online_retail_II.xlsx"
print('开始读取...')
data = pd.read_excel(FILE,sheet_name=None)
print('读取完成')

print('类型',type(data))
print('sheet个数',len(data))
#将所有键取出来,转成列表再打印,直接打印的话是dict格式,会有dict[]这样的包装
print('sheet名字',list(data.keys()))
df = data ['Year 2010-2011']
#打印一张表的长与宽
print(df.shape)
#打印所有列名
print(df.columns.tolist())
#每一列的数据类型
print(df.dtypes)
#打印前5行
print(df.head())
#resolve获取绝对路径,parent可以获取上级目录,这样也就找到了仓库根目录,这里生成了数据的一个sheet的csv文件
BASE = Path(__file__).resolve().parent.parent     # 仓库根目录
DATA = BASE / "projects" / "project2-orders" / "data"    #拼接
df.to_csv(DATA / "retail_2010_2011.csv", index=False, encoding="utf-8")
print("已导出")