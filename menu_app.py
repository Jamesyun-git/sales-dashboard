import pandas as pd
import requests
import streamlit as st

API_URL = "http://localhost:8000/menu"

st.set_page_config(page_title="카페 메뉴 조회", layout="wide")


def fetch_menu(category: str | None = None, max_price: int | None = None) -> pd.DataFrame:
    """API의 /menu를 호출해 표로 돌려준다. 조건은 쿼리 파라미터로 API에 넘긴다."""
    params = {}
    if category:
        params["category"] = category
    if max_price is not None:
        params["max_price"] = max_price
    resp = requests.get(API_URL, params=params, timeout=5)
    resp.raise_for_status()
    items = resp.json()["items"]
    return pd.DataFrame(items, columns=["id", "name", "category", "price", "calories"])


@st.cache_data(ttl=300)
def fetch_all_menu() -> pd.DataFrame:
    """사이드바 선택지(카테고리 목록, 가격 범위)를 만들 전체 메뉴. 5분간 재사용."""
    return fetch_menu()


st.title("카페 메뉴 조회")
st.caption(f"데이터 출처: {API_URL}")

# ---- 전체 메뉴로 선택지 만들기 ----
try:
    all_menu = fetch_all_menu()
except requests.RequestException as e:
    st.error(
        "메뉴 API에 연결하지 못했습니다. API 서버가 켜져 있는지 확인해 주세요.\n\n"
        "실행 방법: main.py가 있는 폴더에서 `python -m uvicorn main:app --reload`\n\n"
        f"오류 내용: {e}"
    )
    st.stop()

if all_menu.empty:
    st.info("API에 등록된 메뉴가 없습니다.")
    st.stop()

# ---- 사이드바 조건 ----
st.sidebar.header("조건 선택")

category_options = ["전체"] + sorted(all_menu["category"].unique())
selected_category = st.sidebar.selectbox("카테고리", category_options)

price_ceiling = int(all_menu["price"].max())
max_price = st.sidebar.slider(
    "최대 가격(원)", min_value=0, max_value=price_ceiling, value=price_ceiling, step=100
)

# ---- 조건을 API에 넘겨 받아오기 ----
try:
    menu = fetch_menu(
        category=None if selected_category == "전체" else selected_category,
        max_price=max_price,
    )
except requests.RequestException as e:
    st.error(f"메뉴를 받아오지 못했습니다: {e}")
    st.stop()

st.sidebar.caption(f"선택 조건: {len(menu)}개 / 전체 {len(all_menu)}개")

if menu.empty:
    st.info("조건에 맞는 메뉴가 없습니다. 왼쪽에서 조건을 바꿔 보세요.")
    st.stop()

menu["calories"] = pd.to_numeric(menu["calories"], errors="coerce")
table = menu.rename(
    columns={"id": "번호", "name": "메뉴", "category": "카테고리",
             "price": "가격", "calories": "칼로리"}
)

st.subheader("메뉴 목록")
st.dataframe(
    table,
    width="stretch",
    hide_index=True,
    column_config={
        "가격": st.column_config.NumberColumn(format="%,d원"),
        "칼로리": st.column_config.NumberColumn(format="%d kcal"),
    },
)

st.subheader("메뉴별 가격")
st.bar_chart(table, x="메뉴", y="가격", sort="-가격")
