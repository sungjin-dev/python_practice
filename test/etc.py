import streamlit as st
import pandas as pd
from datetime import date

st.title("📦 물품 대여 관리")

TOTAL = {"노트북": 5, "빔프로젝터": 2, "마이크": 4}   # 보유 수량

if "stock" not in st.session_state:
    st.session_state.stock = TOTAL.copy()            # 남은 수량
if "logs" not in st.session_state:
    st.session_state.logs = []

with st.form("rental_form", clear_on_submit=True):
    kind = st.radio("구분", ["대여", "반납"], horizontal=True)
    name = st.text_input("이름")
    item = st.selectbox("물품", list(TOTAL))
    qty = st.number_input("수량", min_value=1, value=1)
    submitted = st.form_submit_button("등록")

if submitted:
    left = st.session_state.stock[item]
    if not name.strip():
        st.error("이름을 입력하세요.")
    elif kind == "대여" and qty > left:
        st.error("재고가 부족합니다.")
    elif kind == "반납" and left + qty > TOTAL[item]:
        st.error("대여 중인 수량보다 많이 반납할 수 없습니다.")
    else:
        st.session_state.stock[item] += -qty if kind == "대여" else qty
        st.session_state.logs.append(
            {"날짜": date.today(), "구분": kind, "이름": name.strip(), "물품": item, "수량": qty}
        )
        st.success(f"{kind} 처리했습니다.")

st.subheader("현재 재고")
st.dataframe(pd.DataFrame(st.session_state.stock.items(), columns=["물품", "남은 수량"]), hide_index=True)

if st.session_state.logs:
    st.subheader("대여/반납 내역")
    st.dataframe(pd.DataFrame(st.session_state.logs), hide_index=True)

st.title("📚 스터디·운동 트래커 🏃")

if "records" not in st.session_state:
    st.session_state.records = []

with st.form("tracker_form", clear_on_submit=True):
    day = st.date_input("날짜")
    kind = st.radio("구분", ["스터디", "운동"], horizontal=True)
    content = st.text_input("내용")
    minutes = st.number_input("시간(분)", min_value=1, max_value=1440, value=30)
    submitted = st.form_submit_button("기록 추가")

if submitted:
    if not content.strip():
        st.error("내용을 입력하세요.")
    else:
        st.session_state.records.append(
            {"날짜": day.strftime("%Y-%m-%d"), "구분": kind, "내용": content.strip(), "분": minutes}
        )
        st.success("기록했습니다.")

if st.session_state.records:
    df = pd.DataFrame(st.session_state.records)
    total = df.groupby("구분", as_index=False)["분"].sum()

    st.subheader("구분별 총 시간")
    st.bar_chart(total, x="구분", y="분")
    st.subheader("전체 기록")
    st.dataframe(df, hide_index=True)
else:
    st.info("기록을 추가해 보세요.")   


import streamlit as st
import pandas as pd

st.title("📅 예약 신청 현황 보드")

TIMES = ["10:00", "13:00", "15:00"]   # 예약 시간대
LIMIT = 4                             # 시간대별 정원

if "reservations" not in st.session_state:
    st.session_state.reservations = []

with st.form("reserve_form", clear_on_submit=True):
    name = st.text_input("이름")
    day = st.date_input("예약 날짜")
    time = st.selectbox("시간", TIMES)
    people = st.number_input("인원", min_value=1, max_value=LIMIT, value=1)
    submitted = st.form_submit_button("예약 신청")

if submitted:
    clean_name = name.strip()
    day_text = day.strftime("%Y-%m-%d")

    # 같은 날짜 + 시간의 예약만 모으기
    same = [r for r in st.session_state.reservations
            if r["날짜"] == day_text and r["시간"] == time]
    booked = sum(r["인원"] for r in same)

    if not clean_name:
        st.error("이름을 입력하세요.")
    elif any(r["이름"] == clean_name for r in same):
        st.error("이미 예약한 시간입니다.")
    elif booked + people > LIMIT:
        st.error(f"정원 초과입니다. 남은 자리: {LIMIT - booked}명")
    else:
        st.session_state.reservations.append(
            {"날짜": day_text, "시간": time, "이름": clean_name, "인원": int(people)}
        )
        st.success("예약되었습니다.")

# 현황 보드
st.subheader("날짜별 현황")
view_day = st.date_input("조회 날짜", key="view_day").strftime("%Y-%m-%d")
filtered = [r for r in st.session_state.reservations if r["날짜"] == view_day]

for col, t in zip(st.columns(len(TIMES)), TIMES):
    count = sum(r["인원"] for r in filtered if r["시간"] == t)
    col.metric(t, f"{count}/{LIMIT}명", "마감" if count >= LIMIT else "예약 가능", delta_color="off")

if filtered:
    st.dataframe(pd.DataFrame(filtered), hide_index=True)
else:
    st.info("해당 날짜의 예약이 없습니다.")