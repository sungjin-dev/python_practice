from pathlib import Path
import streamlit as st
import pandas as pd
import config as cf
from common import parse_sales, summarize
from sql_db import (
    sync_csv, 
    insert_cart_order,
    get_products, 
    get_household_budget, 
    init_db, 
    check_order_details)
from datetime import datetime
import sqlite3

conn = sqlite3.connect("customer.db")

cursor = conn.cursor()

init_db(conn)

with open(cf.CSV_PATH, "rb") as f:
    raw = f.read()

st.set_page_config(page_title="미니 POS & 매출 대시보드", layout="wide")
st.title("🏪올인원 미니 POS & 매출 분석기")
st.write("**학습 목표**: 입력(`form`), 상태 유지(`session_state`), 캐싱(`cache_data`), 데이터 시각화를 하나로 통합합니다.")

if "pos_orders" not in st.session_state:
    st.session_state.pos_orders = []

if "messages" not in st.session_state:
    default_message = {"role": "assistant", "content": "안녕하세요! '총매출', '인기상품', '주문건수' 등을 물어보세요."}
    st.session_state.messages = [default_message]

@st.cache_data(ttl=60)
def get_cached_summary(rows):
    return summarize(rows)

if st.button("요약 캐시 초기화"):
    st.session_state.pos_orders = []
    st.sidebar.warning("현장 주문 내역이 초기화되었습니다.")

uploaded = st.file_uploader("UTF-8 CSV", type=["csv"])  

path_check = Path(__file__).resolve().parents[1] /".vscode"/"data"/"sales.csv"  

base_rows = []

try:
    if uploaded :
        base_rows = parse_sales(uploaded.getvalue()) 
        count = sync_csv(base_rows, uploaded.name)
        st.sidebar.success(f"CSV에서 {len(base_rows)}행을 불러왔습니다.")  
    elif path_check.exists():  # 파일 실존 여부 확인할 때는 exists()
        base_rows = parse_sales(path_check.read_bytes())
    else : 
        base_rows= [
            {"product": "book", "quantity": 2, "price": 12000, "date": "2026-11-23"}, 
            {"product": "pen", "quantity": 5, "price": 1500, "date": "2026-11-25"}]
except ValueError as exc:
    st.error(str(exc))  

all_rows = base_rows + st.session_state.pos_orders

all_summary = summarize(all_rows)

tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 매출 대시보드", "💳 POS 주문 입력", "💬 매출 도우미 챗봇", "🧾​가계부 및 월간 지출", "✔️​TO-DO-LIST"])

with tab1:
    choices = ["전체"] + sorted({row["product"]for row in all_rows})  # 리스트 + 연산인듯?
    selected = st.selectbox("조회할 상품 선택", choices)

    if selected == "전체" :
        filtered = all_rows 
    else :
        filtered = [r for r in all_rows if r["product"] == selected]
        
    filtered_summary = summarize(filtered)

    col1, col2, col3 = st.columns(3)

    col1.metric("총매출", f"{filtered_summary['revenue']:,}원")
    col2.metric("총 판매 수량", f"{filtered_summary['quantity']:,}개")
    col3.metric("거래 건수", f"{len(filtered)}건")

    left, right = st.columns([1.2,1])

    st.header("상세 거래 내역")
    st.dataframe(filtered)

    if filtered:
        df = pd.DataFrame(filtered)
        df["subtotal"] = df["quantity"] * df["price"]
        st.dataframe(df, use_container_width = True, hide_index = True)
    else:
        st.info("표시할 데이터가 없습니다.")

    st.header("상품별 매출 비중")

    if filtered_summary["by_product"] :
        st.bar_chart(filtered_summary["by_product"])

with tab2 :
    st.header("신규 현장 주문 등록")

    if "cart" not in st.session_state:
        st.session_state.cart = {}          # {상품명: 수량}
    cart = st.session_state.cart

    # 이전 실행에서 남긴 메시지 출력
    message = st.session_state.pop("message", None)
    if message:
        st.success(message)

    price_map = get_products()

    # price_map = {"book": 12000, "pen": 1500}

    # list(price_map)            # ["book", "pen"]        키
    # list(price_map.keys())     # ["book", "pen"]        위와 같음
    # list(price_map.values())   # [12000, 1500]          값
    # list(price_map.items())    # [("book", 12000), ("pen", 1500)]  키와 값

     # 1. 담기
    p_name = st.selectbox(
        "상품 선택", 
        options=list(price_map.keys()))
    with st.form("pos_form", clear_on_submit=True):
        st.number_input("판매 단가", value=price_map[p_name], disabled=True)
        p_qty = st.number_input("주문 수량", min_value=1, max_value=1000, value=1, step=1)
        added = st.form_submit_button("장바구니 담기")

    if added:
        cart[p_name] = cart.get(p_name, 0) + int(p_qty)   # 같은 상품은 수량 합산 

    st.subheader("장바구니")
    if not cart:
        st.info("장바구니가 비어 있습니다.")

    else :
        items = [
            {"상품": name, "단가": price_map[name], "수량": qty,
             "금액": price_map[name] * qty}
            for name, qty in cart.items()
        ] 
        st.dataframe(items, hide_index=True)
        st.write(f"**합계: {sum(item['금액'] for item in items):,}원**")

    if st.button("주문 확정", type="primary"):
        try:  
            today = datetime.now().strftime("%Y-%m-%d")  
            order_id = insert_cart_order(cart, today)
        except ValueError as e :
            st.error(str(e))
        else :
            st.session_state.cart = {}
            st.session_state.message = f"{order_id}번 주문이 등록되었습니다!"
            st.rerun() 

with tab3 :
    st.header("데이터 기반 간단 Q&A")
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    prompt = st.chat_input("매출에 대해 질문해보세요 (예: 총매출 알려줘, 가장 잘 팔린 상품은?)")

    total_summary = get_cached_summary(all_rows)

    if prompt and prompt.strip():  # in []  방식은 정확히 해당 문자열만 써야함
        if "총매출" in prompt or "매출" in prompt:  
            reply= f"현재 누적 총매출은 **{total_summary['revenue']:,}원**입니다."
        elif "인기" in prompt or "가장" in prompt or "상품" in prompt: 
            if total_summary["by_product"] :
                best = max(total_summary["by_product"].items(), key=lambda x: x[1])
                reply = f"매출 1위 상품은 **{best[0]}**이며, 총 **{best[1]:,}원**의 매출을 기록했습니다."
                
            else: 
                reply = "아직 등록된 상품 데이터가 없습니다."
        elif "수량" in prompt or "건수" in prompt: 
            reply = f"총 거래 건수는 **{len(all_rows)}건**, 총 판매 수량은 **{total_summary['quantity']:,}개**입니다."
        else : 
            reply = "질문을 이해하지 못했습니다. **'총매출'**, **'인기 상품'**, **'판매 수량'** 키워드를 포함해 질문해 주세요!"
    else :
        reply = "아직 질문이 없습니다."
    
    st.session_state.messages.append({"role": "assistant", "content" : reply}) 
    st.session_state.messages = st.session_state.messages[-1:] 

    for message in st.session_state.messages :
        with st.chat_message(message["role"]):
            st.write(message["content"])

with tab4 :
    st.header("가계부 및 월간 지출 분석 페이지")

    st.title("월별 가계부")

    if check_order_details(conn):
        data = get_household_budget()
        df = pd.DataFrame(
                data,
                columns=["order_month", "total_sales", "total_quantity"]
            )
            
        st.bar_chart(data)
        st.dataframe(df, hide_index = True)
    
        max_month = df.loc[df["total_sales"].idxmax()]
        #반환받은 인덱스를 loc에 전달,  total_sales 컬럼에서 최댓값을 가진 행의 인덱스 번호를 반환
        # 코드	의미
        # df.loc[3]	인덱스 3의 행 전체
        # df.loc[3, "order_month"]	인덱스 3의 order_month 값
        # df.loc[:, "total_sales"]	모든 행의 total_sales
        # df.loc[df["total_sales"] > 200000]	소비액이 20만 원 초과인 행
        st.metric(
            label="최대 소비월",
            value=max_month["order_month"],
            delta=f"{max_month['total_sales']:,}원"
        )
    
    else :
        st.error("데이터가 존재하지 않습니다.")
       
with tab5 :       
    st.header("할일 목록")
    if "todos" not in st.session_state:
        st.session_state.todos = []
    new = st.text_input("할 일")
    if st.button("추가") and new.strip():
        st.session_state.todos.append(new.strip())
    if st.button("모두 지우기"):
        st.session_state.todos = []
    for number, todo in enumerate(st.session_state.todos, 1):
        st.write(f"{number}. {todo}")
    st.caption(f"총 {len(st.session_state.todos)}개")

    