import pandas as pd
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/menu"
TIMEOUT_SECONDS = 5
START_HINT = "API 서버 실행 방법: main.py가 있는 폴더에서 `python -m uvicorn main:app --reload`"

st.set_page_config(page_title="카페 메뉴 조회", layout="wide")


def fetch_menu(category: str | None = None, max_price: int | None = None) -> pd.DataFrame:
    """API의 /menu를 호출해 표로 돌려준다. 실패하면 안내 문구를 보여 주고 화면을 멈춘다."""
    params = {}
    if category:
        params["category"] = category
    if max_price is not None:
        params["max_price"] = max_price

    try:
        resp = requests.get(API_URL, params=params, timeout=TIMEOUT_SECONDS)
        resp.raise_for_status()
        items = resp.json()["items"]
    except requests.ConnectionError:
        st.error(f"메뉴 서버에 연결할 수 없습니다. 서버가 꺼져 있는 것 같습니다.\n\n{START_HINT}")
        st.stop()
    except requests.Timeout:
        st.error(
            f"메뉴 서버가 {TIMEOUT_SECONDS}초 안에 응답하지 않았습니다. "
            "잠시 후 새로고침해 주세요."
        )
        st.stop()
    except requests.HTTPError:
        st.error(f"메뉴 서버가 오류를 돌려줬습니다 (상태 코드 {resp.status_code}).")
        st.stop()
    except (ValueError, KeyError):
        st.error("메뉴 서버의 응답 형식이 예상과 다릅니다.")
        st.stop()

    return pd.DataFrame(items, columns=["id", "name", "category", "price", "calories"])


st.title("카페 메뉴 조회")
st.caption(f"데이터 출처: {API_URL}")

# ---- 전체 메뉴로 선택지 만들기 ----
all_menu = fetch_menu()
if all_menu.empty:
    st.info("서버에 등록된 메뉴가 없습니다.")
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
menu = fetch_menu(
    category=None if selected_category == "전체" else selected_category,
    max_price=max_price,
)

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
