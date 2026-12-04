"""Data access layer: Repository interface + SQLite implementation (B4, B5)."""
import sqlite3
from abc import ABC, abstractmethod
from models import Order, Customer, Product, StandardDiscount


class Repository(ABC):
    @abstractmethod
    def add(self, obj): ...

    @abstractmethod
    def get(self, obj_id): ...

    @abstractmethod
    def update(self, obj): ...

    @abstractmethod
    def delete(self, obj_id): ...


class SqliteOrderRepository(Repository):
    def __init__(self, conn):
        self.conn = conn
        self.conn.execute("PRAGMA foreign_keys = ON")

    # ---------- transaction control ----------
    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    # ---------- orders (Repository interface) ----------
    def add(self, order):
        cur = self.conn.execute(
            "INSERT INTO orders (customer_id, order_date, status, discount_percent, cancel_reason) "
            "VALUES (?, ?, ?, ?, ?)",
            (order.customer.customer_id, order.order_date, order.status,
             order.policy.percent, order.cancel_reason))
        order.order_id = cur.lastrowid
        for item in order.items.values():
            self.conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                "VALUES (?, ?, ?, ?)",
                (order.order_id, item.product.product_id, item.quantity, item.unit_price))
        self.conn.commit()
        return order.order_id

    def get(self, order_id):
        row = self.conn.execute(
            "SELECT o.order_id, o.order_date, o.status, o.discount_percent, o.cancel_reason, "
            "c.customer_id, c.name, c.email, c.industry, c.city "
            "FROM orders o JOIN customers c ON c.customer_id = o.customer_id "
            "WHERE o.order_id = ?", (order_id,)).fetchone()
        if row is None:
            return None
        customer = Customer(row[6], row[7], row[8], row[9], customer_id=row[5])
        order = Order(customer, StandardDiscount(row[3]), order_id=row[0],
                      order_date=row[1], status=row[2], cancel_reason=row[4])
        items = self.conn.execute(
            "SELECT p.product_id, p.product_code, p.name, p.unit_price, p.stock_qty, "
            "cat.category_name, oi.quantity "
            "FROM order_items oi "
            "JOIN products p ON p.product_id = oi.product_id "
            "LEFT JOIN categories cat ON cat.category_id = p.category_id "
            "WHERE oi.order_id = ? ORDER BY oi.item_id", (order_id,)).fetchall()
        for pid, code, name, price, stock, cat, qty in items:
            order.add_item(Product(code, name, price, stock, cat, product_id=pid), qty)
        return order

    def update(self, order):
        self.conn.execute(
            "UPDATE orders SET status = ?, discount_percent = ?, cancel_reason = ? "
            "WHERE order_id = ?",
            (order.status, order.policy.percent, order.cancel_reason, order.order_id))
        self.conn.commit()

    def delete(self, order_id):
        self.conn.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
        self.conn.execute("DELETE FROM orders WHERE order_id = ?", (order_id,))
        self.conn.commit()

    def list_orders(self, exclude_status=None):
        ids = [r[0] for r in self.conn.execute(
            "SELECT order_id FROM orders WHERE status <> ? ORDER BY order_id",
            (exclude_status or "",))]
        return [self.get(i) for i in ids]

    def set_status(self, order_id, status, cancel_reason=None):
        """Change status WITHOUT committing, so callers control the transaction."""
        self.conn.execute(
            "UPDATE orders SET status = ?, cancel_reason = COALESCE(?, cancel_reason) "
            "WHERE order_id = ?", (status, cancel_reason, order_id))

    # ---------- customers ----------
    def add_customer(self, customer):
        cur = self.conn.execute(
            "INSERT INTO customers (name, industry, city, email) VALUES (?, ?, ?, ?)",
            (customer.name, customer.industry, customer.city, customer.email))
        self.conn.commit()
        return cur.lastrowid

    def get_customer(self, customer_id):
        r = self.conn.execute(
            "SELECT customer_id, name, email, industry, city FROM customers "
            "WHERE customer_id = ?", (customer_id,)).fetchone()
        if r is None:
            return None
        return Customer(r[1], r[2], r[3], r[4], customer_id=r[0])

    def search_customers(self, text):
        return self.conn.execute(
            "SELECT customer_id, name, industry, city FROM customers "
            "WHERE name LIKE ? ORDER BY customer_id", ("%" + text + "%",)).fetchall()

    # ---------- products ----------
    def add_product(self, product, category_name):
        row = self.conn.execute(
            "SELECT category_id FROM categories WHERE category_name = ?",
            (category_name,)).fetchone()
        if row is None:
            cat_id = self.conn.execute(
                "INSERT INTO categories (category_name) VALUES (?)",
                (category_name,)).lastrowid
        else:
            cat_id = row[0]
        cur = self.conn.execute(
            "INSERT INTO products (product_code, name, category_id, unit_price, stock_qty) "
            "VALUES (?, ?, ?, ?, ?)",
            (product.code, product.name, cat_id, product.unit_price, product.stock))
        self.conn.commit()
        return cur.lastrowid

    def get_product_by_code(self, code):
        r = self.conn.execute(
            "SELECT p.product_id, p.product_code, p.name, p.unit_price, p.stock_qty, "
            "cat.category_name FROM products p "
            "LEFT JOIN categories cat ON cat.category_id = p.category_id "
            "WHERE p.product_code = ?", (code,)).fetchone()
        if r is None:
            return None
        return Product(r[1], r[2], r[3], r[4], r[5], product_id=r[0])

    def get_stock(self, code):
        return self.conn.execute(
            "SELECT stock_qty FROM products WHERE product_code = ?", (code,)).fetchone()[0]

    def reduce_stock_row(self, product_id, qty):
        """Reduce stock only if enough is available. No commit. Returns rows changed."""
        cur = self.conn.execute(
            "UPDATE products SET stock_qty = stock_qty - ? "
            "WHERE product_id = ? AND stock_qty >= ?", (qty, product_id, qty))
        return cur.rowcount

    # ---------- users ----------
    def get_user(self, username):
        return self.conn.execute(
            "SELECT username, password_hash, role FROM users WHERE username = ?",
            (username,)).fetchone()

    def add_user(self, username, password_hash, role):
        self.conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role))
        self.conn.commit()