import config as cf
import sqlite3

def get_connection():  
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
            order_date TEXT NOT NULL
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
    conn.commit()

def sync_csv(rows, source_name):

    conn =get_connection()

    try:
        with conn :  # 성공하면 commit, 예외가 나면 rollback
            conn.execute(
                "CREATE TABLE IF NOT EXISTS import_log (source TEXT PRIMARY KEY)"
            )
            cur = conn.execute(
                "INSERT OR IGNORE INTO import_log (source) VALUES(?)", (source_name,)
            )
            if cur.rowcount == 0: # 이미 가져온 파일
                return 0

            count = 0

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
                 # 주문
                order_id = conn.execute(
                                "INSERT INTO orders (order_date) VALUES (?)",
                                (row["date"],)).lastrowid

                # 주문 상세
                conn.execute("""
                    INSERT INTO order_details (order_id, product_id, quantity, unit_price)
                    VALUES (?, ?, ?, ?)
                """, (order_id, product_id, int(row["quantity"]), price))
                count +=1
            return count
    finally:
        conn.close()

def load_sales():
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT P.product_name, D.quantity, D.unit_price, O.order_date
            FROM order_details AS D
            JOIN orders AS O ON D.order_id = O.order_id
            JOIN products AS P ON D.product_id = P.product_id
            ORDER BY O.order_date""").fetchall()
        return [dict(product=p, quantity=q, price=u, date=d) for p, q, u, d in rows]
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
        return {name: price for name, price in rows}   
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
