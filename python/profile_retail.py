import pandas as pd
pd.set_option("display.max_columns", None)   # 不限制列数
pd.set_option("display.width", 200)          # 加宽终端，避免折行
FILE = r'D:\Develop\data-job\projects\project2-orders\data\retail_2010_2011.csv'
df = pd.read_csv(FILE)
print(df.head())
minus_Quantity = (df["Quantity"] < 0).sum()
zero_Quantity = (df["Quantity"] == 0).sum()
minus_Price = (df["Price"] < 0).sum()
zero_Price = (df["Price"] == 0).sum()
empty_Customer_ID = df['Customer ID'].isna().sum()
empty_Description = df['Description'].isna().sum()
cancel_order = (df['Invoice'].astype(str).str.startswith("C")).sum()  #Invoice里以c开头,为取消单
print('Quantity小于0的数量:',minus_Quantity)
print('Quantity为0的数量:',zero_Quantity)
print('价格为负的数量',minus_Price)
print('价格为0的数量:',zero_Price)
print('顾客id为空值的数量:',empty_Customer_ID)
print('描述为空值的数量:',empty_Description)
print('取消单的数量:',cancel_order)
repetition = df.duplicated().sum()
print('重复的行数:',repetition)
earliest = df['InvoiceDate'].min()
latest = df['InvoiceDate'].max()
print('数据时间是%s到%s'% (earliest,latest))
unique_Invoice = (df['Invoice'].nunique())
print('不同的Invoice的数量',unique_Invoice)
unique_Customer_ID = (df['Customer ID'].nunique())
print('不同的用户数量:',unique_Customer_ID)
check_01 = ((df["Quantity"] < 0)
            & (df['Invoice'].astype(str).str.startswith("C"))).sum()
print('检查负数量且订单号开头为c的数量:',check_01)
check_02 = ((df["Quantity"] < 0)
            & (~df['Invoice'].astype(str).str.startswith("C"))).sum()
print('检查负数量且订单号开头不为c的数量:',check_02)
df_01 = df[(df["Quantity"] < 0)
            & (~df['Invoice'].astype(str).str.startswith("C"))]
print('抽样调查那些负数量的非取消单',df_01.head())
df_02 = df_01[df_01['Description'].notna()]
print(df_02.head(10))
dup = df[df.duplicated(keep=False)]
print("整组重复的行数:", len(dup))
print(dup.sort_values(["Invoice", "StockCode"]).head(12))

