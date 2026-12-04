import sqlite3

con = sqlite3.connect("quickdeal.db")
con.execute("PRAGMA foreign_keys = ON")

# clean up anything left from an earlier run so this can be rerun
con.execute("DELETE FROM customers WHERE email = 'accounts@zenith.example'")
con.execute("DROP VIEW IF EXISTS v_order_summary")
con.execute("DROP INDEX IF EXISTS idx_orders_customer")
con.commit()


def show(title, sql):
    print("\n" + title)
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    print(" | ".join(cols))
    for row in cur.fetchall():
        print(" | ".join(
            f"{v:.2f}" if isinstance(v, float) and c != "discount_percent" else str(v)
            for c, v in zip(cols, row)))


Q1 = """
SELECT o.order_id, c.name AS customer, o.status,
       ROUND(SUM(oi.quantity * oi.unit_price) * (1 - o.discount_percent / 100.0), 2) AS net_amount
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status <> 'Cancelled'
GROUP BY o.order_id
ORDER BY net_amount DESC"""

Q2 = """
SELECT DISTINCT c.industry
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE o.status <> 'Cancelled'
ORDER BY c.industry"""

Q3 = """
SELECT c.name AS customer,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(oi.quantity * oi.unit_price * (1 - o.discount_percent / 100.0)), 2) AS total_net
FROM customers c
CROSS JOIN orders o ON o.customer_id = c.customer_id
CROSS JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status <> 'Cancelled'
GROUP BY c.customer_id
HAVING total_net > 80000
ORDER BY total_net DESC"""

Q4 = """
SELECT p.name AS product, SUM(oi.quantity) AS total_qty
FROM products p
JOIN order_items oi ON oi.product_id = p.product_id
JOIN orders o ON o.order_id = oi.order_id
WHERE o.status <> 'Cancelled'
GROUP BY p.product_id
ORDER BY total_qty DESC, p.name ASC
LIMIT 3"""

Q5 = """
SELECT name, product_code
FROM products
WHERE product_id NOT IN (
    SELECT oi.product_id
    FROM order_items oi
    JOIN orders o ON o.order_id = oi.order_id
    WHERE o.status <> 'Cancelled')"""

Q6 = """
SELECT cat.category_name AS category,
       COUNT(*) AS products,
       ROUND(AVG(p.unit_price), 2) AS avg_price,
       ROUND(MIN(p.unit_price), 2) AS min_price,
       ROUND(MAX(p.unit_price), 2) AS max_price,
       SUM(p.stock_qty) AS total_stock
FROM categories cat
JOIN products p ON p.category_id = cat.category_id
GROUP BY cat.category_id
ORDER BY cat.category_name"""

Q7_INSERT = """
INSERT INTO customers (name, industry, city, email)
VALUES ('Zenith Logistics', 'Logistics', 'Coimbatore', 'accounts@zenith.example')"""

Q7_SELECT = """
SELECT c.name AS customer, COUNT(o.order_id) AS order_count
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id
ORDER BY c.name"""

Q7_DELETE = "DELETE FROM customers WHERE email = 'accounts@zenith.example'"

Q8_VIEW = """
CREATE VIEW v_order_summary AS
SELECT o.order_id,
       c.name AS customer_name,
       o.status,
       ROUND(SUM(oi.quantity * oi.unit_price), 2) AS gross_amount,
       o.discount_percent,
       ROUND(SUM(oi.quantity * oi.unit_price) * (1 - o.discount_percent / 100.0), 2) AS net_amount,
       CASE WHEN SUM(oi.quantity * oi.unit_price) * (1 - o.discount_percent / 100.0) >= 100000
            THEN 'High Value' ELSE 'Standard' END AS priority
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.order_id"""

Q8_INDEX = "CREATE INDEX idx_orders_customer ON orders(customer_id)"

show("Q1. Non-cancelled orders, highest net first", Q1)
show("Q2. Industries with a non-cancelled order", Q2)
show("Q3. Customers with total net above 80,000", Q3)
show("Q4. Top 3 products by quantity", Q4)
show("Q5. Products never sold", Q5)
show("Q6. Category summary", Q6)

con.execute(Q7_INSERT)
show("Q7. All customers with order count (after INSERT)", Q7_SELECT)
cur = con.execute(Q7_DELETE)
print("DELETE of Zenith Logistics affected rows:", cur.rowcount)
con.commit()

con.execute(Q8_VIEW)
show("Q8. SELECT * FROM v_order_summary WHERE priority = 'High Value'",
     "SELECT * FROM v_order_summary WHERE priority = 'High Value'")


def plan(label):
    print("\nQ8. Query plan for Q3 " + label + ":")
    for r in con.execute("EXPLAIN QUERY PLAN " + Q3):
        print("  ", r[3])


plan("BEFORE index")
con.execute(Q8_INDEX)
plan("AFTER index")
con.commit()
con.close()