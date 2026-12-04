import sqlite3
from models import (Product, Customer, Order, StandardDiscount, BulkOrderDiscount,
                    InvalidDiscountError, InsufficientStockError)
from repository import SqliteOrderRepository

apex = Customer("Apex Solutions", "accounts@apex.example", "IT Services", "Chennai", customer_id=1)
laptop = Product("P001", "Laptop Pro 14", 65000, 40, "Computers", product_id=1)
mouse = Product("P002", "Wireless Mouse", 800, 200, "Accessories", product_id=2)

print("--- 1. Order with StandardDiscount(5) ---")
o = Order(apex, StandardDiscount(5))
o.add_item(laptop, 2)
o.add_item(mouse, 5)
print(f"{o.gross():.2f}, {o.net():.2f}, {o.priority()}")

print("\n--- 2. Duplicate product ---")
try:
    o.add_item(mouse, 1)
except ValueError as e:
    print("ValueError:", e)

print("\n--- 3. StandardDiscount(35) ---")
try:
    StandardDiscount(35)
except InvalidDiscountError as e:
    print("InvalidDiscountError:", e)

print("\n--- 4. BulkOrderDiscount ---")
print(f"{BulkOrderDiscount().net_amount(50000, 20):.2f}")
print(f"{BulkOrderDiscount().net_amount(50000, 19):.2f}")

print("\n--- 5. Polymorphism ---")
for policy in [StandardDiscount(10), BulkOrderDiscount(5)]:
    print(f"{policy.net_amount(100000, 25):.2f}")

print("\n--- 6. Insufficient stock ---")
try:
    laptop.reduce_stock(50)
except InsufficientStockError as e:
    print("InsufficientStockError:", e)

print("\n--- 7. Repository (add / get / update / delete) ---")
con = sqlite3.connect("quickdeal.db")
repo = SqliteOrderRepository(con)
loaded = repo.get(1001)
print(loaded)
loaded.status = "Approved"
repo.update(loaded)
print("After update:", repo.get(1001))
loaded.status = "Shipped"
repo.update(loaded)          # restore original status
print("Restored   :", repo.get(1001))
con.close()