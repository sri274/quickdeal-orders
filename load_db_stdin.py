import sqlite3, sys, os

sql = sys.stdin.read()
db = "quickdeal.db"
if os.path.exists(db):
    os.remove(db)

con = sqlite3.connect(db)
con.execute("PRAGMA foreign_keys = ON")
con.executescript(sql)
print(con.execute("SELECT COUNT(*) FROM orders").fetchone())
print(con.execute("SELECT COUNT(*) FROM order_items").fetchone())
print(con.execute("SELECT SUM(quantity) FROM order_items").fetchone())
con.close()