import csv
from datetime import date
import io

FIELDS = ['product', 'quantity', 'price', 'date']

def parse_sales(raw):
    if len(raw) > 100_000:
        raise ValueError("파일은 100KB이하로 준비하세요.")
    try :
        text = raw.decode('utf-8-sig')
        reader = csv.DictReader(io.StringIO(text), strict=True)
        #strict=True : SV 파서가 잘못된 CSV 문법(구문)을 만났을 때 csv.Error 예외를 발생시키는 옵션
        if reader.fieldnames != FIELDS:
            raise ValueError('필수 열 순서: product, quantity, price, date')
        rows = []
        for number, source in enumerate(reader,2): # 2는 칼럼제외 2번째 행부터
            print(source)
            if len(rows) >=1000:
                raise ValueError('데이터는 1000행 이하로 준비하세요.')
            if set(source) != set(FIELDS) or None in source.values():
                raise ValueError(f'{number}번째 레코드의 열을 확인하세요.')
            product = source['product'].strip()    
            if not product or len(product) > 40:   #VARCHAR2(40) 이런 느낌
                raise ValueError('상품명은 1~40글자입니다.')
            numeric = []
            for name in ('quantity', 'price'):
                value = source[name].strip()
                if not value.isascii() or not value.isdecimal():
                    raise ValueError(f'{name}에는 양의 정수를 입력하세요.')
                value = int(value)
                if not 1 <= value <= 1_000_000:
                    raise ValueError(f'{name}은 1~1000000 범위입니다.')
                numeric.append(value)

            raw_date = source['date'].strip()
            try:
                parsed_date = date.fromisoformat(raw_date) # 실제 존재하는 날짜인지 검사 및 형식 테스트
            except ValueError as exc:
                raise ValueError(
                    f'{number}번째 행: date는 YYYY-MM-DD 형식의 유효한 날짜여야 합니다.'
                ) from exc    
            rows.append(dict(
                product=product, 
                quantity=numeric[0], 
                price=numeric[1],
                date= parsed_date.isoformat()
                ))
        return rows
    except UnicodeDecodeError as exc:
        raise ValueError('UTF-8 CSV를 사용하세요.') from exc
    except csv.Error as exc:
        raise ValueError('CSV형식을 확인하세요.') from exc

def summarize(rows):
    by_product = {}
    for row in rows:
        name = row['product']
        by_product[name] = by_product.get(name,0) + row['quantity'] * row['price']
    return {'revenue':sum(by_product.values()),
            'quantity':sum(row['quantity'] for row in rows),
            'by_product':by_product}