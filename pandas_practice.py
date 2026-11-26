from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).parent / "sales_sample.csv"

# CSV 불러오기 (utf-8-sig: 파일 맨 앞의 BOM 표시를 제거해 첫 열 이름이 깨지지 않게 함)
df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")

print("=== 1. 행·열 개수 ===")
rows, cols = df.shape
print(f"행: {rows}개, 열: {cols}개")

print("\n=== 2. 열 이름과 자료형 ===")
print(df.dtypes.to_string())

print("\n=== 3. 열별 빈칸 개수 ===")
print(df.isna().sum().to_string())

print("\n=== 4. 숫자 열 요약 ===")
print(df.describe().round(1).to_string())

print("\n=== 5. 서울 지역 · 매출 10만 원 이상 주문 ===")
is_seoul = df["region"] == "서울"
is_big = df["sales"] >= 100000
seoul_big = df[is_seoul & is_big]
print(f"{len(seoul_big)}건")

print("\n=== 6. 지역별 매출 합계 (큰 순서) ===")
region_sales = df.groupby("region")["sales"].sum().sort_values(ascending=False)
print(region_sales.to_string())

print("\n=== 7. 월별 매출 합계 ===")
month = pd.to_datetime(df["date"]).dt.strftime("%Y-%m")
monthly_sales = df.groupby(month)["sales"].sum()
print(monthly_sales.to_string())

print("\n=== 8. 범주별 매출 합계 (큰 순서) ===")
category_sales = df.groupby("category")["sales"].sum().sort_values(ascending=False)
print(category_sales.to_string())
