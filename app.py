import os
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="영업팀 매출 현황", layout="wide")

# 기본은 sales_sample.csv이고, 점검 스크립트(check_empty.py)는 SALES_DATA로 다른 파일을 지정한다.
DATA_PATH = Path(__file__).parent / os.environ.get("SALES_DATA", "sales_sample.csv")
REQUIRED_COLUMNS = ["date", "region", "category", "sales", "quantity"]


@st.cache_data
def load_raw(path: str, modified_time: float) -> pd.DataFrame:
    """CSV를 그대로 읽는다. 파일이 바뀌면(modified_time이 달라지면) 캐시를 새로 만든다."""
    return pd.read_csv(path, encoding="utf-8-sig")


st.title("영업팀 매출 현황")
st.caption("데이터 기준: 2026년 1~10월")

# ---- 1) 데이터 파일 확인 ----
if not DATA_PATH.exists():
    st.error(
        f"데이터 파일 '{DATA_PATH.name}'을(를) 찾을 수 없습니다.\n\n"
        f"찾아본 위치: `{DATA_PATH.parent}`\n\n"
        "파일 이름이 정확한지, app.py와 같은 폴더에 있는지 확인한 뒤 새로고침해 주세요."
    )
    st.stop()

try:
    raw = load_raw(str(DATA_PATH), DATA_PATH.stat().st_mtime)
except (UnicodeDecodeError, pd.errors.EmptyDataError, pd.errors.ParserError):
    st.error(
        f"데이터 파일 '{DATA_PATH.name}'을(를) 읽을 수 없습니다. 파일이 비어 있거나, CSV 형식이 아니거나, 한글 저장 방식(인코딩)이 UTF-8이 아닙니다.\n\n"
        "엑셀에서 'CSV UTF-8(쉼표로 분리)' 형식으로 다시 저장한 뒤 새로고침해 주세요."
    )
    st.stop()

# ---- 2) 필요한 열 확인 ----
missing = [col for col in REQUIRED_COLUMNS if col not in raw.columns]
if missing:
    st.error(
        f"데이터 파일에 꼭 필요한 열이 없습니다: **{', '.join(missing)}**\n\n"
        f"필요한 열: {', '.join(REQUIRED_COLUMNS)}\n\n"
        "파일 첫 줄의 열 이름을 확인해 고친 뒤 새로고침해 주세요."
    )
    st.stop()

# ---- 값 정리: 형식이 잘못된 행은 빼고 알려 주기 ----
df = raw[REQUIRED_COLUMNS].copy()
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["sales"] = pd.to_numeric(df["sales"], errors="coerce")
df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
df = df.dropna(subset=["date", "region", "category", "sales"])
df["region"] = df["region"].astype(str)
df["category"] = df["category"].astype(str)

dropped = len(raw) - len(df)
if df.empty:
    st.error(
        "데이터 파일에 쓸 수 있는 행이 없습니다. 날짜·지역·카테고리·매출 값이 비어 있거나 형식이 잘못됐습니다.\n\n"
        "날짜는 2026-01-01, 매출은 숫자로 적혀 있는지 확인한 뒤 새로고침해 주세요."
    )
    st.stop()
if dropped:
    st.warning(
        f"값이 비어 있거나 형식이 잘못된 {dropped:,}건은 계산에서 뺐습니다. "
        "정확한 숫자가 필요하면 원본 파일에서 해당 행을 고쳐 주세요."
    )

# ---- 사이드바 조건 ----
st.sidebar.header("조건 선택")

region_options = sorted(df["region"].unique())
selected_regions = st.sidebar.multiselect("지역", region_options, default=region_options)

category_options = ["전체"] + sorted(df["category"].unique())
selected_category = st.sidebar.selectbox("카테고리", category_options)

min_date = df["date"].min().date()
max_date = df["date"].max().date()
if min_date < max_date:
    start_date, end_date = st.sidebar.slider(
        "기간",
        min_value=min_date,
        max_value=max_date,
        value=(min_date, max_date),
        format="YYYY-MM-DD",
    )
else:
    # 날짜가 하루뿐이면 슬라이더를 만들 수 없으므로 그 날짜로 고정
    start_date = end_date = min_date
    st.sidebar.caption(f"기간: {min_date} (데이터가 하루치뿐입니다)")

# ---- 조건으로 거르기 ----
is_region = df["region"].isin(selected_regions)
if selected_category == "전체":
    is_category = pd.Series(True, index=df.index)
else:
    is_category = df["category"] == selected_category
is_period = df["date"].dt.date.between(start_date, end_date)

filtered = df[is_region & is_category & is_period]

st.sidebar.caption(f"선택 조건: {len(filtered):,}건 / 전체 {len(df):,}건")

# ---- 3) 0건이면 안내만 보여 주고 멈추기 ----
if filtered.empty:
    st.info(
        "선택한 조건에 맞는 주문이 0건입니다. "
        "왼쪽에서 지역을 더 고르거나 카테고리를 '전체'로 바꾸거나 기간을 늘려 조건을 넓혀 보세요."
    )
    st.stop()

tab_summary, tab_detail = st.tabs(["요약", "상세 데이터"])

with tab_summary:
    total_sales = filtered["sales"].sum()
    order_count = len(filtered)
    avg_order = total_sales / order_count

    col1, col2, col3 = st.columns(3)
    col1.metric("총 매출", f"{total_sales:,.0f}원")
    col2.metric("주문 건수", f"{order_count:,}건")
    col3.metric("평균 주문액", f"{avg_order:,.0f}원")

    st.subheader("월별 매출 추이")
    monthly = (
        filtered.groupby(filtered["date"].dt.strftime("%Y-%m"))["sales"].sum()
        .rename_axis("월").reset_index(name="매출")
    )
    st.line_chart(monthly, x="월", y="매출")

    st.subheader("지역별 매출")
    by_region = (
        filtered.groupby("region")["sales"].sum()
        .rename_axis("지역").reset_index(name="매출")
    )
    st.bar_chart(by_region, x="지역", y="매출", sort="-매출")

with tab_detail:
    st.dataframe(filtered, width="stretch", hide_index=True)
