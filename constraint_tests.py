import sqlite3

con = sqlite3.connect("quickdeal.db")
con.execute("PRAGMA foreign_keys = ON")

tests = [
    ("1. Negative price",
     "INSERT INTO products (product_code, name, unit_price) VALUES ('P099','Bad',-5)"),
    ("2. Duplicate product code",
     "INSERT INTO products (product_code, name, unit_price) VALUES ('P001','Dup',100)"),
    ("3. Order for customer 99",
     "INSERT INTO orders (customer_id, order_date) VALUES (99,'2026-12-01')"),
    ("4. Discount 35",
     "INSERT INTO orders (customer_id, order_date, discount_percent) VALUES (1,'2026-12-01',35)"),
    ("5. Duplicate item in same order",
     "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (1001,1,1,65000)"),
]

for name, sql in tests:
    try:
        con.execute(sql)
        print(name, "-> UNEXPECTEDLY SUCCEEDED")
    except sqlite3.IntegrityError as e:
        print(name, "->", e)

con.rollback()
con.close()