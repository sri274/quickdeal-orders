"""Business logic tier (B5, B6, B8): rules R1-R8, transactions, logging, security."""
import hashlib
import hmac
import json
import logging
import os
import secrets
import sqlite3
from datetime import date

from models import (Customer, Product, Order, StandardDiscount, QuickDealError,
                    InsufficientStockError, OrderStateError)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "app.log")
REPORT_FILE = os.path.join(BASE_DIR, "report.json")
CLERK_DISCOUNT_LIMIT = 10
PBKDF2_ROUNDS = 200_000

log = logging.getLogger("quickdeal")


def setup_logging():
    """Write INFO / WARN / ERROR lines to app.log."""
    if log.handlers:
        return
    logging.addLevelName(logging.WARNING, "WARN")
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-5s | %(message)s", "%Y-%m-%d %H:%M:%S"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)


# ---------- extra exceptions used by the service ----------
class PermissionDeniedError(QuickDealError):
    pass


class NotFoundError(QuickDealError):
    pass


class DuplicateRecordError(QuickDealError):
    pass


# ---------- password hashing (salted PBKDF2) ----------
def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, rounds, salt_hex, hash_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt_hex), int(rounds))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except ValueError:
        return False


class QuickDealService:
    def __init__(self, repo):
        self.repo = repo

    # ---------- login ----------
    def login(self, username, password):
        user = self.repo.get_user(username)
        if user is not None and verify_password(password, user[1]):
            log.info(f"User {username} logged in as {user[2]}")
            return {"username": user[0], "role": user[2]}
        log.warning(f"Failed login attempt for username '{username}'")
        return None

    # ---------- customers and products ----------
    def add_customer(self, name, industry, city, email):
        customer = Customer(name, email, industry, city)       # validates input
        try:
            new_id = self.repo.add_customer(customer)
        except sqlite3.IntegrityError:
            log.warning(f"Duplicate customer email rejected: {email}")
            raise DuplicateRecordError("A customer with this email already exists.")
        log.info(f"Customer {new_id} added: {name}")
        return new_id

    def add_product(self, code, name, category, price, stock):
        product = Product(code, name, price, stock, category)  # validates input
        try:
            new_id = self.repo.add_product(product, category)
        except sqlite3.IntegrityError:
            log.warning(f"Duplicate product code rejected: {code}")
            raise DuplicateRecordError("A product with this code already exists.")
        log.info(f"Product {code} added")
        return new_id

    def find_product(self, code):
        product = self.repo.get_product_by_code(code)
        if product is None:
            raise NotFoundError(f"Product {code} not found.")
        return product

    def search_customers(self, text):
        return self.repo.search_customers(text)

    # ---------- orders ----------
    def get_order(self, order_id):
        order = self.repo.get(order_id)
        if order is None:
            raise NotFoundError(f"Order {order_id} not found.")
        return order

    def place_order(self, user, customer_id, cart, discount):
        customer = self.repo.get_customer(customer_id)
        if customer is None:
            raise NotFoundError(f"Customer {customer_id} not found.")
        if not cart:
            raise ValueError("The cart is empty.")
        policy = StandardDiscount(discount)                    # R3: 0 to 30
        if user["role"] == "CLERK" and discount > CLERK_DISCOUNT_LIMIT:   # R7b
            log.warning(f"Discount {discount:.2f}% denied for role {user['role']}")
            raise PermissionDeniedError("Discounts above 10% need a\nMANAGER login.")
        order = Order(customer, policy, order_date=date.today().isoformat(),
                      status="Submitted")
        for code, qty in cart.items():
            order.add_item(self.find_product(code), qty)
        self.repo.add(order)
        log.info(f"Order {order.order_id} created for customer {customer_id}, "
                 f"net {order.net():.2f}")
        return order

    def ship_order(self, order_id):
        """R6: all-or-nothing. One transaction: commit if every item is updated."""
        order = self.get_order(order_id)
        if order.status == "Shipped":
            raise OrderStateError(f"Order {order_id} is already Shipped.")
        if order.status == "Cancelled":
            raise OrderStateError(f"Order {order_id} is Cancelled and cannot be shipped.")
        changes = []                                            # list of tuples
        try:
            for item in order.items.values():
                code = item.product.code
                before = self.repo.get_stock(code)
                if self.repo.reduce_stock_row(item.product.product_id, item.quantity) == 0:
                    raise InsufficientStockError(
                        f"Insufficient stock for {item.product.name}. "
                        f"Available: {before}, Requested: {item.quantity}")
                changes.append((code, before, before - item.quantity))
            self.repo.set_status(order_id, "Shipped")
            self.repo.commit()
        except Exception as exc:
            self.repo.rollback()
            log.error(f"Ship order {order_id} failed: {exc}")
            log.info(f"Transaction rolled back for order {order_id}")
            raise
        log.info(f"Order {order_id} shipped")
        return changes

    def cancel_order(self, user, order_id, reason):
        order = self.get_order(order_id)
        if not reason or not reason.strip():
            raise ValueError("A cancellation reason is required.")
        if order.status == "Shipped":
            raise OrderStateError("Shipped orders cannot be cancelled.")
        if order.status == "Cancelled":
            raise OrderStateError(f"Order {order_id} is already Cancelled.")
        if order.status == "Approved" and user["role"] != "MANAGER":
            log.warning(f"Cancel of Approved order {order_id} denied for role {user['role']}")
            raise PermissionDeniedError("Only a MANAGER can cancel an Approved order.")
        self.repo.set_status(order_id, "Cancelled", reason.strip())
        self.repo.commit()
        log.info(f"Order {order_id} cancelled: {reason.strip()}")

    # ---------- reports ----------
    def report(self):
        orders = self.repo.list_orders(exclude_status="Cancelled")          # R8
        rows = [(o.order_id, o.customer.name, o.net(), o.priority()) for o in orders]
        high = sum(1 for r in rows if r[3] == "High Value")
        return {"orders_counted": len(rows),
                "total_net_value": round(sum(r[2] for r in rows), 2),
                "by_priority": {"High Value": high, "Standard": len(rows) - high},
                "rows": rows}

    def export_report(self, path=REPORT_FILE):
        data = self.report()
        per_customer = {}
        for _, customer, net, _ in data["rows"]:
            per_customer[customer] = per_customer.get(customer, 0) + net
        top = sorted(per_customer.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        out = {"generated_on": date.today().isoformat(),
               "orders_counted": data["orders_counted"],
               "total_net_value": data["total_net_value"],
               "by_priority": data["by_priority"],
               "top_customers": [{"customer": c, "net_value": round(v, 2)} for c, v in top]}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
        log.info(f"Report exported to {os.path.basename(path)}")
        return path
    