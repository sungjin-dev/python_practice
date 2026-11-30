import config as cf
import hashlib
import sqlite3

def get_connection():  # DB 연결은 여기 한 곳에서만
    cf.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(cf.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")   
    # PRAGMA는 SQLite의 데이터베이스 설정이나 내부 동작을 조회·변경하기 위한 명령어
    return conn  # 재사용 할 수 있게 객체 반환

def init_db(conn):

    cursor = conn.cursor()

   # 1. 상품 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            price INTEGER NOT NULL
        )
    """)

      # 2. 주문 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_date TEXT NOT NULL,
            source TEXT              -- CSV 파일명, 현장 주문은 NULL
        )
    """)

    # 3. 주문 상세 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_details (
            detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)
    # 4. CSV 가져오기 기록
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS import_log (
            source TEXT PRIMARY KEY,
            file_hash TEXT NOT NULL
        )
    """)
    conn.commit()

def sync_csv(rows, source_name, raw):
    """CSV 한 파일 = 그 파일명의 전체 데이터.
    내용이 같으면 건너뛰고, 바뀌었으면 그 파일에서 온 주문만 교체한다."""
    file_hash = hashlib.sha256(raw).hexdigest()
    conn = get_connection()
    try:
        with conn:  # 성공하면 commit, 예외가 나면 rollback
            same = conn.execute(
                "SELECT 1 FROM import_log WHERE file_hash = ?", (file_hash,)).fetchone()
            if same:  # 이름이 달라도 내용이 같으면 이미 가져온 것
                return 0

            # 같은 이름의 이전 버전 삭제 (상세 → 주문 순서)
            conn.execute("""
                DELETE FROM order_details WHERE order_id IN
                    (SELECT order_id FROM orders WHERE source = ?)""", (source_name,))
            conn.execute("DELETE FROM orders WHERE source = ?", (source_name,))

            for row in rows:
                price = int(row["price"])
                found = conn.execute(
                    "SELECT product_id FROM products WHERE product_name = ?",
                    (row["product"],)).fetchone()
                if found:
                    product_id = found[0]
                else:
                    product_id = conn.execute(
                        "INSERT INTO products (product_name, price) VALUES (?, ?)",
                        (row["product"], price)).lastrowid

                order_id = conn.execute(
                    "INSERT INTO orders (order_date, source) VALUES (?, ?)",
                    (row["date"], source_name)).lastrowid

                conn.execute("""
                    INSERT INTO order_details (order_id, product_id, quantity, unit_price)
                    VALUES (?, ?, ?, ?)
                """, (order_id, product_id, int(row["quantity"]), price))

            conn.execute(
                "INSERT OR REPLACE INTO import_log (source, file_hash) VALUES (?, ?)",
                (source_name, file_hash))
            return len(rows)
    finally:
        conn.close()

def insert_cart_order(cart, date):
    """cart 예: {"book:2, "pen" : 5}"""   
    conn = get_connection()
    try:
        cursor = conn.cursor()

        #주문은 한 번만 생성
        cursor.execute("INSERT INTO orders (order_date) VALUES (?)", (date,)) 
        order_id = cursor.lastrowid              # (date,)처럼 쉼표가 있어야 튜플이 됨

        # 상품 수만큼 상세 생성
        for product_name, quantity in cart.items():
            cursor.execute(
                "SELECT product_id, price FROM products WHERE product_name = ?",
                (product_name,))  
            found = cursor.fetchone()
            if found is None:
                raise ValueError(f"존재하지 않는 상품입니다.{product_name}")
            product_id, unit_price = found

            cursor.execute("""
                INSERT INTO order_details(order_id, product_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)         
            """, (order_id, product_id, quantity, unit_price))
        conn.commit()      # 전부 성공해야 저장
        return order_id
    except Exception:
        conn.rollback()    # 하나라도 실패하면 전부 취소
        raise
    finally:
        conn.close()

def get_products():
    conn = get_connection()
    try:
        rows = conn.execute("SELECT product_name, price FROM products").fetchall()
        return {name: price for name, price in rows}   # {"book": 12000, "pen": 1500}
    finally:
        conn.close()

def load_sales():
    """대시보드, 챗봇이 함께 쓰는 단일 데이터 원본"""
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT P.product_name, D.quantity, D.unit_price, O.order_date
            FROM order_details AS D
            JOIN orders AS O ON D.order_id = O.order_id
            JOIN products AS P ON D.product_id = P.product_id
            ORDER BY O.order_date, D.detail_id""").fetchall()
        return [dict(product=p, quantity=q, price=u, date=d) for p, q, u, d in rows]
    finally:
        conn.close()

def get_household_budget():
    conn = get_connection()
    try:
        return conn.execute("""
            SELECT
                SUBSTR(B.order_date, 1, 7) AS order_month,
                SUM(A.unit_price * A.quantity) AS total_sales,
                SUM(A.quantity) AS total_quantity
            FROM order_details AS A
            JOIN orders AS B ON A.order_id = B.order_id
            GROUP BY order_month
            ORDER BY order_month""").fetchall()
    finally:
        conn.close()
