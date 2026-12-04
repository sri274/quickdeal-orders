"""B7: unit tests (TC01-TC10) and the S1-S10 integration test.

Every test runs against a fresh in-memory SQLite database seeded with the
Section 2 data (schema.sql + seed.sql), so the real quickdeal.db is never touched.
Run from the project folder:  python -m unittest discover -s tests -v
"""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from models import (StandardDiscount, BulkOrderDiscount,          # noqa: E402
                    InvalidDiscountError, InsufficientStockError)
from repository import SqliteOrderRepository                      # noqa: E402
from service import QuickDealService, PermissionDeniedError, hash_password  # noqa: E402


def build_service():
    """Create an in-memory database, load schema + seed, add the two users."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    for name in ("schema.sql", "seed.sql"):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            conn.executescript(f.read())
    repo = SqliteOrderRepository(conn)
    conn.execute("DELETE FROM users")
    repo.add_user("meera", hash_password("Meera@123"), "CLERK")
    repo.add_user("karthik", hash_password("Karthik@123"), "MANAGER")
    conn.commit()
    return conn, QuickDealService(repo)


class QuickDealTestCase(unittest.TestCase):
    def setUp(self):
        self.conn, self.service = build_service()
        self.clerk = self.service.login("meera", "Meera@123")

    def tearDown(self):
        self.conn.close()

    def stock(self, code):
        return self.service.find_product(code).stock


class UnitTests(QuickDealTestCase):
    def test_tc01_standard_discount(self):
        self.assertAlmostEqual(StandardDiscount(5).net_amount(134000, 7), 127300.00, places=2)

    def test_tc02_bulk_discount_applies(self):
        self.assertAlmostEqual(BulkOrderDiscount().net_amount(50000, 20), 49000.00, places=2)

    def test_tc03_bulk_discount_does_not_apply(self):
        self.assertAlmostEqual(BulkOrderDiscount().net_amount(50000, 19), 50000.00, places=2)

    def test_tc04_invalid_discount(self):
        with self.assertRaises(InvalidDiscountError):
            StandardDiscount(35)

    def test_tc05_reduce_stock(self):
        product = self.service.find_product("P003")
        self.assertEqual(product.stock, 120)
        product.reduce_stock(10)
        self.assertEqual(product.stock, 110)

    def test_tc06_insufficient_stock(self):
        product = self.service.find_product("P001")
        self.assertEqual(product.stock, 40)
        with self.assertRaises(InsufficientStockError):
            product.reduce_stock(50)
        self.assertEqual(product.stock, 40, "stock must not change after the error")

    def test_tc07_duplicate_item_in_order(self):
        order = self.service.get_order(1001)          # already contains P002
        mouse = self.service.find_product("P002")
        with self.assertRaises(ValueError) as ctx:
            order.add_item(mouse, 1)
        self.assertIn("Duplicate product P002", str(ctx.exception))

    def test_tc08_rollback_on_failed_shipping(self):
        order = self.service.place_order(self.clerk, 1, {"P003": 3, "P001": 50}, 0)
        with self.assertRaises(InsufficientStockError):
            self.service.ship_order(order.order_id)
        self.assertEqual(self.stock("P003"), 120, "P003 must stay at its original stock")
        self.assertEqual(self.stock("P001"), 40)
        self.assertEqual(self.service.get_order(order.order_id).status, "Submitted")

    def test_tc09_foreign_key_protects_customer(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("DELETE FROM customers WHERE customer_id = 1")
        count = self.conn.execute(
            "SELECT COUNT(*) FROM customers WHERE customer_id = 1").fetchone()[0]
        self.assertEqual(count, 1, "customer 1 must still exist")

    def test_tc10_priority_label_boundary(self):
        self.service.add_product("T001", "Test item 99999.99", "Computers", 99999.99, 10)
        self.service.add_product("T002", "Test item 100000", "Computers", 100000.00, 10)
        below = self.service.place_order(self.clerk, 1, {"T001": 1}, 0)
        at = self.service.place_order(self.clerk, 1, {"T002": 1}, 0)
        self.assertEqual(below.priority(), "Standard")
        self.assertEqual(at.priority(), "High Value")


class IntegrationTest(QuickDealTestCase):
    """Runs scenario steps S1 to S10 in order and checks the final stock and statuses.
    S11 (report.json export) is left out on purpose so the real report.json is not overwritten."""

    def test_scenario_s1_to_s10(self):
        svc = self.service

        # S1 / S2: login
        self.assertIsNone(svc.login("meera", "wrong123"), "S1: wrong password must fail")
        user = svc.login("meera", "Meera@123")
        self.assertEqual((user["username"], user["role"]), ("meera", "CLERK"), "S2")

        # S3: report on the seed data
        data = svc.report()
        self.assertAlmostEqual(data["total_net_value"], 403550.00, places=2)
        self.assertEqual(data["orders_counted"], 5)
        self.assertEqual(data["by_priority"]["High Value"], 2)
        self.assertEqual(data["by_priority"]["Standard"], 3)

        # S4: place order 1007
        o1007 = svc.place_order(user, 2, {"P003": 3, "P002": 4}, 5)
        self.assertEqual(o1007.order_id, 1007)
        self.assertAlmostEqual(o1007.gross(), 13700.00, places=2)
        self.assertAlmostEqual(o1007.net(), 13015.00, places=2)
        self.assertEqual(o1007.priority(), "Standard")
        self.assertEqual(o1007.status, "Submitted")

        # S5: clerk cannot give 20 percent
        with self.assertRaises(PermissionDeniedError):
            svc.place_order(user, 1, {"P001": 1}, 20)

        # S6: search
        found = svc.search_customers("nov")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][1], "Nova Healthcare")

        # S7: ship order 1002
        svc.ship_order(1002)
        self.assertEqual(self.stock("P003"), 110)
        self.assertEqual(self.stock("P002"), 190)
        self.assertEqual(svc.get_order(1002).status, "Shipped")

        # S8: place order 1008
        o1008 = svc.place_order(user, 1, {"P003": 3, "P001": 50}, 0)
        self.assertEqual(o1008.order_id, 1008)
        self.assertAlmostEqual(o1008.gross(), 3260500.00, places=2)
        self.assertEqual(o1008.priority(), "High Value")

        # S9: shipping 1008 fails and rolls back
        with self.assertRaises(InsufficientStockError):
            svc.ship_order(1008)
        self.assertEqual(svc.get_order(1008).status, "Submitted")
        self.assertEqual(self.stock("P003"), 110)
        self.assertEqual(self.stock("P001"), 40)

        # S10: cancel order 1007
        svc.cancel_order(user, 1007, "Customer changed requirements")
        self.assertEqual(svc.get_order(1007).status, "Cancelled")

        # Final state
        self.assertEqual(svc.get_order(1001).status, "Shipped")
        self.assertEqual(svc.get_order(1002).status, "Shipped")
        self.assertEqual(svc.get_order(1008).status, "Submitted")
        self.assertEqual((self.stock("P001"), self.stock("P002"), self.stock("P003")),
                         (40, 190, 110))


if __name__ == "__main__":
    unittest.main()