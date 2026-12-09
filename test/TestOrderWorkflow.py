import os
import sys
import unittest
import uuid

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from dao.implementation.InventoryServiceImpl import InventoryServiceImpl
from dao.implementation.MedicineServiceImpl import MedicineServiceImpl
from dao.implementation.MongoSyncService import MongoSyncService
from dao.implementation.OrderServiceImpl import OrderServiceImpl
from dao.implementation.PaymentServiceImpl import PaymentServiceImpl
from dao.implementation.ReportServiceImpl import ReportServiceImpl
from dao.implementation.UserServiceImpl import UserServiceImpl
from entity.User import User
from exception.AuthenticationException import AuthenticationException
from exception.ExpiredMedicineException import ExpiredMedicineException
from exception.InsufficientStockException import InsufficientStockException
from exception.OrderException import OrderException
from exception.PrescriptionRequiredException import PrescriptionRequiredException
from util.PropertyUtil import PropertyUtil


class TestOrderWorkflow(unittest.TestCase):
    """End-to-end terminal DAO & database workflow tests."""

    def setUp(self):
        self.user_service = UserServiceImpl()
        self.med_service = MedicineServiceImpl()
        self.inv_service = InventoryServiceImpl()
        self.order_service = OrderServiceImpl()
        self.payment_service = PaymentServiceImpl()
        self.report_service = ReportServiceImpl()
        self.mongo_sync = MongoSyncService()

    def test_authentication_and_profile_update(self):
        with self.assertRaises(AuthenticationException):
            self.user_service.Authenticate("john_doe", "wrong_password")

        uniq = uuid.uuid4().hex[:6]
        new_user = User(
            None,
            "Test",
            "Customer",
            f"term_{uniq}@example.com",
            "9998887776",
            "Initial Terminal Address",
            f"term_{uniq}",
            "",
            "Customer",
        )
        created = self.user_service.RegisterUser(new_user, "secret123")
        self.assertIsNotNone(created.UserID)

        created.Address = "Updated Terminal Address"
        updated = self.user_service.UpdateUserProfile(created)
        self.assertEqual(updated.Address, "Updated Terminal Address")

    def test_search_and_filter_medicines(self):
        meds = self.med_service.SearchMedicines(
            query="Paracetamol",
            min_price=10,
            max_price=100,
            in_stock_only=True,
            include_expired=False,
        )
        self.assertTrue(len(meds) >= 1)
        for m in meds:
            self.assertGreaterEqual(m.Price, 10)
            self.assertLessEqual(m.Price, 100)
            self.assertGreater(m.StockQuantity, 0)
            self.assertFalse(m.IsExpired)

    def test_full_order_rx_stock_and_cancel_lifecycle(self):
        customer = self.user_service.Authenticate("john_doe", "customer123")
        other_customer = self.user_service.Authenticate("priya_nair", "customer123")

        meds = self.med_service.SearchMedicines(in_stock_only=True, include_expired=False)
        otc_med = next(m for m in meds if not m.RequiresPrescription and m.StockQuantity >= 5)
        rx_med = next(m for m in meds if m.RequiresPrescription and m.StockQuantity >= 5)

        initial_otc_stock = otc_med.StockQuantity
        initial_rx_stock = rx_med.StockQuantity

        # 1. Quantity > stock rejected
        with self.assertRaises(InsufficientStockException):
            self.order_service.CreateOrder(
                customer.UserID,
                [{"MedicineID": otc_med.MedicineID, "Quantity": initial_otc_stock + 25}],
                "221B Green Park Road",
                "UPI",
            )

        # 2. Expired medicine rejected
        expired_med = next(
            m for m in self.med_service.SearchMedicines(include_expired=True) if m.IsExpired
        )
        with self.assertRaises(ExpiredMedicineException):
            self.order_service.CreateOrder(
                customer.UserID,
                [{"MedicineID": expired_med.MedicineID, "Quantity": 1}],
                "221B Green Park Road",
                "UPI",
            )

        # 3. Prescription-required medicine without prescription rejected
        with self.assertRaises(PrescriptionRequiredException):
            self.order_service.CreateOrder(
                customer.UserID,
                [{"MedicineID": rx_med.MedicineID, "Quantity": 1}],
                "221B Green Park Road",
                "UPI",
            )

        # 4. Valid order creation with prescription path
        order = self.order_service.CreateOrder(
            customer.UserID,
            [
                {"MedicineID": otc_med.MedicineID, "Quantity": 2},
                {"MedicineID": rx_med.MedicineID, "Quantity": 1},
            ],
            "221B Green Park Road, Bengaluru",
            "Card",
            prescription_path="rx_john_2026.pdf",
        )
        self.assertEqual(order.OrderStatus, "Pending")
        self.assertEqual(order.PrescriptionStatus, "Pending Verification")

        # 5. Another customer cannot cancel john_doe's order
        with self.assertRaises(OrderException):
            self.order_service.CancelOrder(order.OrderID, other_customer.UserID, "Customer")

        # 6. Cannot confirm before Rx verification
        with self.assertRaises(PrescriptionRequiredException):
            self.order_service.UpdateOrderStatus(order.OrderID, "Confirmed")

        # 7. Verify Rx & Confirm -> transactional stock deduction
        self.order_service.VerifyPrescription(order.OrderID, "Verified")
        confirmed = self.order_service.UpdateOrderStatus(order.OrderID, "Confirmed")
        self.assertEqual(confirmed.OrderStatus, "Confirmed")
        self.assertEqual(
            self.med_service.GetMedicineById(otc_med.MedicineID).StockQuantity,
            initial_otc_stock - 2,
        )
        self.assertEqual(
            self.med_service.GetMedicineById(rx_med.MedicineID).StockQuantity,
            initial_rx_stock - 1,
        )

        # 8. Cancel confirmed order -> stock restored & payment refunded
        cancelled = self.order_service.CancelOrder(order.OrderID, customer.UserID, "Customer")
        self.assertEqual(cancelled.OrderStatus, "Cancelled")
        self.assertEqual(cancelled.PaymentStatus, "Refunded")
        self.assertEqual(
            self.med_service.GetMedicineById(otc_med.MedicineID).StockQuantity,
            initial_otc_stock,
        )
        self.assertEqual(
            self.med_service.GetMedicineById(rx_med.MedicineID).StockQuantity,
            initial_rx_stock,
        )

    def test_reports_and_db_connection_check(self):
        summary = self.report_service.GetDashboardSummary()
        self.assertIn("total_medicines", summary)
        self.assertIn("total_revenue", summary)

        mongo_props = PropertyUtil.get_mongo_properties()
        self.assertEqual(mongo_props["database"], "MediCartDB")

        status = self.mongo_sync.CheckConnections()
        self.assertIn("Connected", status["sqlserver"])
        self.assertIn("mongodb", status)


if __name__ == "__main__":
    unittest.main()
