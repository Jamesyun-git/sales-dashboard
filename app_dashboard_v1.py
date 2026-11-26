from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="매출 대시보드", layout="wide")

DATA_PATH = Path(__file__).parent / "sales_sample.csv"


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig", parse_dates=["date"])
    return df


df = load_data()

# ---- 사이드바 필터 ----
st.sidebar.header("필터")

regions = sorted(df["region"].unique())
selected_regions = st.sidebar.multiselect("지역", regions, default=regions)

min_date, max_date = df["date"].min().date(), df["date"].max().date()
date_range = st.sidebar.date_input(
    "기간", value=(min_date, max_date), min_value=min_date, max_value=max_date
)

# 날짜를 하나만 고른 상태(선택 중)도 처리
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start, end = date_range
else:
    start = end = date_range[0] if isinstance(date_range, (list, tuple)) else date_range

filtered = df[
    df["region"].isin(selected_regions)
    & (df["date"].dt.date >= start)
    & (df["date"].dt.date <= end)
]

# ---- 본문 ----
st.title("매출 대시보드")
st.caption(f"{start} ~ {end} · 지역: {', '.join(selected_regions) if selected_regions else '선택 없음'}")

if filtered.empty:
    st.warning("선택한 조건에 해당하는 데이터가 없습니다.")
    st.stop()

# 상단 KPI
col1, col2 = st.columns(2)
col1.metric("총 매출", f"{filtered['sales'].sum():,.0f}원")
col2.metric("주문 건수", f"{len(filtered):,}건")

# 가운데: 월별 매출
st.subheader("월별 매출")
monthly = (
    filtered.assign(월=filtered["date"].dt.strftime("%Y-%m"))
    .groupby("월", as_index=False)["sales"]
    .sum()
    .rename(columns={"sales": "매출"})
)
st.bar_chart(monthly, x="월", y="매출", height=360)

# 아래: 상세 표
st.subheader("상세 데이터")
table = (
    filtered.sort_values("date")
    .rename(columns={"date": "날짜", "region": "지역", "category": "카테고리",
                     "sales": "매출", "quantity": "수량"})
)
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "날짜": st.column_config.DateColumn(format="YYYY-MM-DD"),
        "매출": st.column_config.NumberColumn(format="%,d원"),
    },
)
