"""Domain classes for QuickDeal Order Manager (B4)."""
from abc import ABC, abstractmethod


# ---------- custom exceptions (exception hierarchy) ----------
class QuickDealError(Exception):
    """Base class for all application errors."""


class InsufficientStockError(QuickDealError):
    pass


class InvalidDiscountError(QuickDealError):
    pass


class OrderStateError(QuickDealError):
    pass


# ---------- discount policies (abstraction, inheritance, polymorphism) ----------
class DiscountPolicy(ABC):
    """Abstract base class: every policy must implement net_amount."""

    @abstractmethod
    def net_amount(self, gross, total_qty):
        ...


class StandardDiscount(DiscountPolicy):
    def __init__(self, percent):
        if not 0 <= percent <= 30:
            raise InvalidDiscountError("Discount must be between 0 and 30 percent.")
        self.percent = percent

    def net_amount(self, gross, total_qty):
        return round(gross * (1 - self.percent / 100), 2)


class BulkOrderDiscount(StandardDiscount):
    def __init__(self, percent=0, min_qty=20, extra=2):
        super().__init__(percent)
        self.min_qty = min_qty
        self.extra = extra

    def net_amount(self, gross, total_qty):
        total_percent = self.percent
        if total_qty >= self.min_qty:
            total_percent += self.extra
        return round(gross * (1 - total_percent / 100), 2)


# ---------- entities ----------
class Product:
    def __init__(self, code, name, unit_price, stock_qty, category=None, product_id=None):
        if unit_price <= 0:
            raise ValueError("Unit price must be greater than zero.")
        if stock_qty < 0:
            raise ValueError("Stock cannot be negative.")
        self.product_id = product_id
        self.code = code
        self.name = name
        self.category = category
        self.unit_price = unit_price
        self.__stock = stock_qty          # private (name-mangled)

    @property
    def stock(self):                      # read-only access through a property
        return self.__stock

    def reduce_stock(self, qty):
        if qty > self.__stock:
            raise InsufficientStockError(
                f"Insufficient stock for {self.name}. "
                f"Available: {self.__stock}, Requested: {qty}")
        self.__stock -= qty


class Customer:
    def __init__(self, name, email, industry=None, city=None, customer_id=None):
        if not name or not name.strip():
            raise ValueError("Customer name is required.")
        if "@" not in email:
            raise ValueError("Email must contain @.")
        self.customer_id = customer_id
        self.name = name
        self.email = email
        self.industry = industry
        self.city = city


class OrderItem:
    def __init__(self, product, quantity):
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        self.product = product
        self.quantity = quantity
        self.unit_price = product.unit_price   # price frozen at order time

    def line_total(self):
        return self.quantity * self.unit_price


class Order:
    HIGH_VALUE_LIMIT = 100000

    def __init__(self, customer, policy, order_id=None, order_date=None,
                 status="Draft", cancel_reason=None):
        self.customer = customer
        self.policy = policy                  # composition: an Order has a policy
        self.order_id = order_id
        self.order_date = order_date
        self.status = status
        self.cancel_reason = cancel_reason
        self.items = {}                       # dict keyed by product code

    def add_item(self, product, qty=1):       # default argument
        if product.code in self.items:
            raise ValueError(f"Duplicate product {product.code} in order")
        self.items[product.code] = OrderItem(product, qty)

    def total_qty(self):
        return sum(i.quantity for i in self.items.values())

    def gross(self):
        return sum(i.line_total() for i in self.items.values())

    def net(self):
        return self.policy.net_amount(self.gross(), self.total_qty())

    def priority(self):
        return "High Value" if self.net() >= self.HIGH_VALUE_LIMIT else "Standard"

    def __str__(self):
        return (f"Order {self.order_id} | {self.customer.name} | "
                f"Gross {self.gross():.2f} | Net {self.net():.2f} | "
                f"{self.priority()} | {self.status}")