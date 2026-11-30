import config as cf
import sqlite3

conn = sqlite3.connect(cf.DB_PATH)

def get_connection():
    conn = sqlite3.connect(cf.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")   # 여기 한 곳에만
    return conn

def insert_sales(rows):

    conn = sqlite3.connect(cf.DB_PATH) 
    try:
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


        for row in rows:
            price = int(row["price"])
        cursor.execute(
                "SELECT product_id FROM products WHERE product_name = ?",
                (row["product"],))
        found = cursor.fetchone()  
# 상품이 있으면:  (1,)     ← 컬럼이 하나여도 튜플,  상품이 없으면:  None
# fetchone()	(1,)	None
# fetchall()	[(1,), (2,)] (튜플의 리스트)
        if found:
            product_id = found[0]
        else:
            cursor.execute(
                "INSERT INTO products (product_name, price) VALUES (?, ?)",
                (row["product"], price))
            product_id = cursor.lastrowid

        # 주문
        cursor.execute(
            "INSERT INTO orders (order_date) VALUES (?)",
            (row["date"],))
        order_id = cursor.lastrowid

        # 주문 상세
        cursor.execute("""
            INSERT INTO order_details (order_id, product_id, quantity, unit_price)
            VALUES (?, ?, ?, ?)
        """, (order_id, product_id, int(row["quantity"]), price))

        conn.commit()
    except Exception:
        conn.rollback()
        raise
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