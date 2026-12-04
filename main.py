"""Presentation tier: menu-driven command-line program (B5)."""
import getpass
import os
import sqlite3

from models import QuickDealError, InsufficientStockError
from repository import SqliteOrderRepository
from service import (QuickDealService, setup_logging, PermissionDeniedError,
                     BASE_DIR, log)

DB_FILE = os.path.join(BASE_DIR, "quickdeal.db")
MAX_ATTEMPTS = 3


# ---------- small reusable input functions (all return values) ----------
def ask_text(prompt, allow_blank=False):
    while True:
        value = input(prompt).strip()
        if value or allow_blank:
            return value
        print("This field cannot be empty. Please try again.")


def ask_int(prompt, minimum=None, min_message=None):
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            print(f"'{raw}' is not a whole number. Please try again.")
            continue
        if minimum is not None and value < minimum:
            print(min_message or f"Value must be at least {minimum}.")
            continue
        return value


def ask_float(prompt, low=None, high=None, range_message=None):
    while True:
        raw = input(prompt).strip()
        try:
            value = float(raw)
        except ValueError:
            print(f"'{raw}' is not a number. Please try again.")
            continue
        if (low is not None and value < low) or (high is not None and value > high):
            print(range_message or f"Value must be between {low} and {high}.")
            continue
        return value


# ---------- login ----------
def login(service):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        username = input("Username: ").strip()
        password = getpass.getpass("Password: ")
        user = service.login(username, password)
        if user:
            print(f"Welcome, {user['username']} ({user['role']})")
            return user
        print("Invalid username or password.")
        print(f"(Attempt {attempt} of {MAX_ATTEMPTS})")
    print("Too many failed attempts. Goodbye.")
    return None


# ---------- menu actions ----------
def add_customer(service, user):
    name = ask_text("Customer name: ")
    industry = ask_text("Industry: ", allow_blank=True)
    city = ask_text("City: ", allow_blank=True)
    while True:
        email = ask_text("Email: ")
        if "@" in email:
            break
        print("Email must contain @. Please try again.")
    new_id = service.add_customer(name, industry, city, email)
    print(f"Customer {new_id} added: {name}")


def add_product(service, user):
    code = ask_text("Product code: ").upper()
    name = ask_text("Product name: ")
    category = ask_text("Category: ")
    price = ask_float("Unit price: ", low=0.01,
                      range_message="Price must be greater than zero.")
    stock = ask_int("Opening stock: ", minimum=0,
                    min_message="Stock cannot be negative.")
    service.add_product(code, name, category, price, stock)
    print(f"Product {code} added: {name}")


def place_order(service, user):
    customer_id = ask_int("Customer ID: ", minimum=1)
    cart = {}                      # dictionary: product code -> quantity
    seen = set()                   # set: catches duplicate product codes
    while True:
        code = input("Product code (blank to finish): ").strip().upper()
        if code == "":
            if cart:
                break
            print("Add at least one product.")
            continue
        if code in seen:
            print(f"Product {code} is already in the cart.")
            continue
        try:
            service.find_product(code)
        except QuickDealError as exc:
            print(f"[ERROR] {exc}")
            continue
        qty = ask_int("Quantity: ", minimum=1,
                      min_message="Quantity must be greater than zero.")
        seen.add(code)
        cart[code] = qty
    discount = ask_float("Discount %: ", low=0, high=30,
                         range_message="Discount must be between 0 and 30 percent.")
    try:
        order = service.place_order(user, customer_id, cart, discount)
    except PermissionDeniedError as exc:
        print(f"[DENIED] {exc} Order not created.")
        return
    print(f"Order {order.order_id} created for {order.customer.name}")
    print(f"Gross {order.gross():.2f} | Discount {order.policy.percent:.2f}%")
    print(f"Net {order.net():.2f} | {order.priority()} | {order.status}")


def ship_order(service, user):
    order_id = ask_int("Order ID: ", minimum=1)
    try:
        changes = service.ship_order(order_id)
    except InsufficientStockError as exc:
        print("[ERROR] " + str(exc).replace(". Available", ".\nAvailable"))
        print("Transaction rolled back.")
        order = service.get_order(order_id)
        print(f"Order {order_id} remains {order.status}.")
        print("Stock unchanged: " + ", ".join(
            f"{i.product.code} = {i.product.stock}" for i in order.items.values()))
        return
    print(f"Order {order_id} shipped.")
    print("Stock updated:")
    for code, before, after in changes:
        print(f"  {code}: {before} -> {after}")


def cancel_order(service, user):
    order_id = ask_int("Order ID: ", minimum=1)
    while True:
        reason = input("Reason: ").strip()
        if reason:
            break
        print("A cancellation reason is required.")
    service.cancel_order(user, order_id, reason)
    print(f"Order {order_id} cancelled.")


def view_order(service, user):
    order_id = ask_int("Order ID: ", minimum=1)
    order = service.get_order(order_id)
    print(order)
    print(f"Date: {order.order_date} | Discount: {order.policy.percent:.2f}%")
    for item in order.items.values():
        print(f"  {item.product.code} {item.product.name} x {item.quantity} "
              f"@ {item.unit_price:.2f} = {item.line_total():.2f}")
    if order.cancel_reason:
        print(f"Cancel reason: {order.cancel_reason}")


def reports(service, user):
    data = service.report()
    print(f"Total net value (excl. cancelled): {data['total_net_value']:.2f}")
    print(f"Orders counted: {data['orders_counted']}")
    pr = data["by_priority"]
    print(f"High Value: {pr['High Value']} | Standard: {pr['Standard']}")


def search_customer(service, user):
    text = ask_text("Search text: ")
    results = service.search_customers(text)
    if not results:
        print("No customers found.")
        return
    for cid, name, industry, city in results:
        print(f"{cid} | {name} | {industry} | {city}")


def export_report(service, user):
    service.export_report()
    print("report.json written (see Section B9)")


MENU = [
    ("1", "Add customer", add_customer),
    ("2", "Add product", add_product),
    ("3", "Place order", place_order),
    ("4", "Ship order", ship_order),
    ("5", "Cancel order", cancel_order),
    ("6", "View order", view_order),
    ("7", "Reports", reports),
    ("8", "Search customer", search_customer),
    ("9", "Export report (JSON)", export_report),
    ("0", "Exit", None),
]
ACTIONS = {key: action for key, _, action in MENU}


def main():
    setup_logging()
    conn = sqlite3.connect(DB_FILE)
    service = QuickDealService(SqliteOrderRepository(conn))
    try:
        user = login(service)
        if user is None:
            return
        while True:
            print("\n==== QuickDeal Order Manager ====")
            for key, label, _ in MENU:
                print(f"{key}. {label}")
            choice = input("Menu choice: ").strip()
            if choice == "0":
                print("Goodbye.")
                break
            action = ACTIONS.get(choice)
            if action is None:
                print("Please choose a number from the menu.")
                continue
            try:
                action(service, user)
            except PermissionDeniedError as exc:
                print(f"[DENIED] {exc}")
            except QuickDealError as exc:
                print(f"[ERROR] {exc}")
            except ValueError as exc:
                print(f"[ERROR] {exc}")
            except sqlite3.Error as exc:
                log.error(f"Database error: {exc}")
                print("[ERROR] A database problem occurred. Please try again.")
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()