import sqlite3, os

base = os.path.dirname(os.path.abspath(__file__))
db = os.path.join(base, "quickdeal.db")

if os.path.exists(db):
    os.remove(db)

con = sqlite3.connect(db)
con.execute("PRAGMA foreign_keys = ON")
with open(os.path.join(base, "schema.sql"), encoding="utf-8") as f:
    con.executescript(f.read())
with open(os.path.join(base, "seed.sql"), encoding="utf-8") as f:
    con.executescript(f.read())

print(con.execute("SELECT COUNT(*) FROM orders").fetchone())
print(con.execute("SELECT COUNT(*) FROM order_items").fetchone())
print(con.execute("SELECT SUM(quantity) FROM order_items").fetchone())
con.close()