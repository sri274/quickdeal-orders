"""B6 demo: transactions, rollback and friendly error handling."""
import os
import sqlite3
from service import setup_logging, log, BASE_DIR

setup_logging()
conn = sqlite3.connect(os.path.join(BASE_DIR, "quickdeal.db"))
conn.execute("PRAGMA foreign_keys = ON")


def stock(code):
    return conn.execute("SELECT stock_qty FROM products WHERE product_code = ?",
                        (code,)).fetchone()[0]


def accessories():
    return conn.execute(
        "SELECT p.name, p.unit_price FROM products p "
        "JOIN categories c ON c.category_id = p.category_id "
        "WHERE c.category_name = 'Accessories' ORDER BY p.product_id").fetchall()


print("=== Test 1: ship order 1008, failure and rollback ===")
try:
    conn.execute("UPDATE products SET stock_qty = stock_qty - 3 "
                 "WHERE product_code = 'P003'")
    print("Inside transaction: P003 =", stock("P003"))
    available = stock("P001")
    if available < 50:
        raise ValueError("Insufficient stock for Laptop Pro 14. "
                         f"Available: {available}, Requested: 50")
    conn.commit()
except ValueError as exc:
    conn.rollback()
    log.error(f"Ship order 1008 failed: {exc}")
    print("[ERROR]", exc)
    print("Transaction rolled back.")
print("After rollback: P003 =", stock("P003"), "| P001 =", stock("P001"))

print("\n=== Test 2: raise Accessories prices by 10 percent, then ROLLBACK ===")
conn.execute("UPDATE products SET unit_price = ROUND(unit_price * 1.10, 2) "
             "WHERE category_id = (SELECT category_id FROM categories "
             "WHERE category_name = 'Accessories')")
print("Inside transaction:")
for name, price in accessories():
    print(f"  {name}: {price:.2f}")
conn.rollback()
print("After rollback:")
for name, price in accessories():
    print(f"  {name}: {price:.2f}")

print("\n=== Test 3: delete customer 1 (Apex Solutions) ===")
try:
    conn.execute("DELETE FROM customers WHERE customer_id = 1")
    conn.commit()
    print("Customer deleted.")
except sqlite3.IntegrityError as exc:
    conn.rollback()
    log.error(f"Delete customer 1 failed: {exc}")
    print("Customer has orders and cannot be deleted.")
    print(f"(Logged: {exc})")

conn.close()