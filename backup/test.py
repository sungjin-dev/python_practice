import pytest

# parse_sales 함수와 FIELDS가 정의된 모듈명(예: sales_parser)에 맞게 import 경로를 수정하세요.
from common import parse_sales


def _over_rows_bytes() -> bytes:
  lines = ["product,quantity,price,date"]
  for i in range(1001):
    lines.append(f"item_{i},1,1000,2026-02-13")
  return ("\n".join(lines)).encode("utf-8")


@pytest.mark.parametrize(
    ("case_name", "raw_bytes", "expected_msg_part"),
    [
        (
            "헤더 순서 불일치",
            b"product,price,quantity,date\nbook,12000,1,2026-02-13\n",
            "필수 열 순서",
        ),
        (
            "CSV 인용부호 문법 오류(strict=True)",  # b = bytes 리터럴(원시 데이터)
            b'product,quantity,price,date\n"book,1,12000,2026-02-13\n',
            "잘못된 CSV 형식",
        ),
        (
            "데이터 행 열 부족",
            (
                b"product,quantity,price,date\nbook,1,12000\npen,5,1500,2026-06-17\n"
            ),
            "2번째 레코드의 열을 확인하세요",
        ),
        (
            "데이터 행 열 초과",
            b"product,quantity,price,date\nbook,1,12000,2026-02-13,extra_col\n",
            "2번째 레코드의 열을 확인하세요",
        ),
        (
            "상품명 공백만 입력",
            b'product,quantity,price,date\n"   ",1,12000,2026-02-13\n',
            "상품명은 1~40글자입니다",
        ),
        (
            "상품명 길이 40자 초과",
            (
                b"product,quantity,price,date\n"
                b"very_long_product_name_exceeding_forty_characters_limit,1,12000,2026-02-13\n"
            ),
            "상품명은 1~40글자입니다",
        ),
        (
            "수량 0 입력",
            b"product,quantity,price,date\nbook,0,12000,2026-02-13\n",
            "quantity은 1~1000000 범위입니다",
        ),
        (
            "수량 음수 입력",
            b"product,quantity,price,date\npen,-2,1500,2026-06-17\n",
            "양의 정수를 입력하세요",
        ),
        (
            "단가 소수 입력",
            b"product,quantity,price,date\nnote,3,1500.5,2026-07-24\n",
            "양의 정수를 입력하세요",
        ),
        (
            "단가 상한(1,000,000) 초과",
            b"product,quantity,price,date\nbook,1,1000001,2026-02-13\n",
            "price은 1~1000000 범위입니다",
        ),
        (
            "날짜 슬래시 구분자 형식 오류",
            b"product,quantity,price,date\nbook,1,12000,2026/02/13\n",
            "YYYY-MM-DD 형식의 유효한 날짜",
        ),
        (
            "존재하지 않는 달력 날짜(2월 30일)",
            b"product,quantity,price,date\npen,5,1500,2026-02-30\n",
            "YYYY-MM-DD 형식의 유효한 날짜",
        ),
        (
            "날짜 문자열 파싱 불가",
            b"product,quantity,price,date\nnote,4,2500,not-a-date\n",
            "YYYY-MM-DD 형식의 유효한 날짜",
        ),
        (
            "최대 행 수(1000행) 초과",
            _over_rows_bytes(),
            "1000행 이하",
        ),
        (
            "최대 파일 크기(100KB) 초과",
            b"a" * 100_001,
            "100KB 이하",
        ),
    ],
)
def test_parse_sales_invalid_cases(case_name, raw_bytes, expected_msg_part):
  with pytest.raises(ValueError) as exc_info:
    parse_sales(raw_bytes)

  assert expected_msg_part in str(
      exc_info.value
  ), f"[{case_name}] 실제 메시지: {exc_info.value}"

#   pytest -v test_parse_sales.py

# pytest                  # 현재 폴더 이하 test_*.py 자동 탐색 및 실행
# pytest -v               # 각 테스트 함수/파라미터 케이스별 통과·실패 상세 출력
# pytest -k "date"        # 테스트 이름에 "date"가 포함된 항목만 선택 실행
# pytest -x               # 첫 번째 실패가 나오면 즉시 중단