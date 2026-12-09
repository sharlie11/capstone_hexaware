import uuid

from dao.abstract.IOrderService import IOrderService
from entity.Order import Order
from entity.OrderItem import OrderItem
from exception.ExpiredMedicineException import ExpiredMedicineException
from exception.InsufficientStockException import InsufficientStockException
from exception.MedicineNotFoundException import MedicineNotFoundException
from exception.OrderException import OrderException
from exception.PrescriptionRequiredException import PrescriptionRequiredException
from util.DBConnUtil import DBConnUtil


class OrderServiceImpl(IOrderService):
    """Transactional SQL Server DAO implementation for Orders & OrderItems."""

    VALID_STATUSES = {
        "Pending",
        "Confirmed",
        "Preparing",
        "Out for Delivery",
        "Delivered",
        "Rejected",
        "Cancelled",
    }

    ALLOWED_TRANSITIONS = {
        "Pending": {"Confirmed", "Rejected", "Cancelled"},
        "Confirmed": {"Preparing", "Out for Delivery", "Delivered", "Cancelled"},
        "Preparing": {"Out for Delivery", "Delivered", "Cancelled"},
        "Out for Delivery": {"Delivered"},
        "Delivered": set(),
        "Rejected": set(),
        "Cancelled": set(),
    }

    STOCK_DEDUCTED_STATUSES = {"Confirmed", "Preparing", "Out for Delivery", "Delivered"}

    def _fetch_order_items(self, cursor, order_id: int):
        cursor.execute(
            """
            SELECT oi.OrderItemID, oi.OrderID, oi.MedicineID, oi.Quantity,
                   oi.UnitPrice, oi.Subtotal, m.MedicineName, m.Brand, m.RequiresPrescription
            FROM dbo.OrderItems oi
            INNER JOIN dbo.Medicines m ON oi.MedicineID = m.MedicineID
            WHERE oi.OrderID = ?
            ORDER BY oi.OrderItemID
            """,
            (order_id,),
        )
        return [
            OrderItem(
                OrderItemID=r[0],
                OrderID=r[1],
                MedicineID=r[2],
                Quantity=r[3],
                UnitPrice=r[4],
                Subtotal=r[5],
                MedicineName=r[6],
                Brand=r[7],
                RequiresPrescription=r[8],
            )
            for r in cursor.fetchall()
        ]

    def _row_to_order(self, cursor, row) -> Order:
        if row is None:
            return None
        order = Order(
            OrderID=row[0],
            CustomerID=row[1],
            PharmacyID=row[2],
            OrderDate=row[3],
            TotalAmount=row[4],
            OrderStatus=row[5],
            DeliveryAddress=row[6],
            PrescriptionPath=row[7],
            PrescriptionStatus=row[8],
            Notes=row[9],
            CustomerName=f"{row[10]} {row[11]}".strip(),
            CustomerEmail=row[12],
            CustomerPhone=row[13],
            PaymentMethod=row[14],
            PaymentStatus=row[15],
        )
        order.Items = self._fetch_order_items(cursor, order.OrderID)
        return order

    BASE_SELECT = """
        SELECT
            o.OrderID, o.CustomerID, o.PharmacyID, o.OrderDate, o.TotalAmount,
            o.OrderStatus, o.DeliveryAddress, o.PrescriptionPath, o.PrescriptionStatus, o.Notes,
            u.FirstName, u.LastName, u.Email, u.PhoneNumber,
            p.PaymentMethod, p.PaymentStatus
        FROM dbo.Orders o
        INNER JOIN dbo.Users u ON o.CustomerID = u.UserID
        LEFT JOIN dbo.Payments p ON o.OrderID = p.OrderID
    """

    def CreateOrder(
        self,
        customer_id: int,
        items: list,
        delivery_address: str,
        payment_method: str,
        prescription_path: str = None,
        notes: str = None,
    ) -> Order:
        if not items:
            raise OrderException("Order must contain at least one medicine.")
        if not delivery_address or not delivery_address.strip():
            raise OrderException("Delivery address is required.")
        if payment_method not in ("Card", "UPI", "NetBanking", "Cash on Delivery"):
            raise OrderException("Invalid payment method.")

        # Normalize & merge duplicate MedicineIDs in request
        qty_by_med = {}
        for item in items:
            med_id = int(item["MedicineID"])
            qty = int(item["Quantity"])
            if qty <= 0:
                raise OrderException("Medicine quantity must be at least 1.")
            qty_by_med[med_id] = qty_by_med.get(med_id, 0) + qty

        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()

            validated_lines = []
            total_amount = 0.0
            requires_rx = False
            pharmacy_id = None

            for med_id, qty in qty_by_med.items():
                cursor.execute(
                    """
                    SELECT m.MedicineID, m.PharmacyID, m.MedicineName, m.Price,
                           m.RequiresPrescription, m.IsActive,
                           ISNULL(i.StockQuantity, 0) AS StockQuantity,
                           i.ExpiryDate,
                           CASE WHEN i.ExpiryDate IS NOT NULL AND i.ExpiryDate <= CAST(GETDATE() AS DATE)
                                THEN 1 ELSE 0 END AS IsExpired
                    FROM dbo.Medicines m
                    LEFT JOIN dbo.Inventory i ON m.MedicineID = i.MedicineID
                    WHERE m.MedicineID = ?
                    """,
                    (med_id,),
                )
                row = cursor.fetchone()
                if row is None or not row[5]:
                    raise MedicineNotFoundException(
                        f"Medicine ID {med_id} is unavailable."
                    )

                med_pharmacy_id, med_name, unit_price, med_rx, _, stock_qty, _, is_expired = (
                    row[1],
                    row[2],
                    float(row[3]),
                    bool(row[4]),
                    row[5],
                    int(row[6]),
                    row[7],
                    bool(row[8]),
                )

                if is_expired:
                    raise ExpiredMedicineException(
                        f"'{med_name}' has expired and cannot be purchased."
                    )

                if stock_qty < qty:
                    raise InsufficientStockException(
                        f"Insufficient stock for '{med_name}'. Available: {stock_qty}, requested: {qty}."
                    )

                if med_rx:
                    requires_rx = True
                if pharmacy_id is None:
                    pharmacy_id = med_pharmacy_id

                subtotal = round(unit_price * qty, 2)
                total_amount = round(total_amount + subtotal, 2)
                validated_lines.append((med_id, qty, unit_price, subtotal))

            if requires_rx and not prescription_path:
                raise PrescriptionRequiredException(
                    "One or more medicines in your cart require a valid prescription upload."
                )

            rx_status = "Pending Verification" if requires_rx else "Not Required"

            cursor.execute(
                """
                INSERT INTO dbo.Orders
                    (CustomerID, PharmacyID, TotalAmount, OrderStatus, DeliveryAddress,
                     PrescriptionPath, PrescriptionStatus, Notes)
                OUTPUT INSERTED.OrderID
                VALUES (?, ?, ?, 'Pending', ?, ?, ?, ?)
                """,
                (
                    customer_id,
                    pharmacy_id,
                    total_amount,
                    delivery_address.strip(),
                    prescription_path,
                    rx_status,
                    notes,
                ),
            )
            order_id = cursor.fetchone()[0]

            for med_id, qty, unit_price, subtotal in validated_lines:
                cursor.execute(
                    """
                    INSERT INTO dbo.OrderItems (OrderID, MedicineID, Quantity, UnitPrice, Subtotal)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (order_id, med_id, qty, unit_price, subtotal),
                )

            initial_pay_status = "Pending" if payment_method == "Cash on Delivery" else "Paid"
            tx_ref = (
                f"COD-{order_id}-{uuid.uuid4().hex[:6].upper()}"
                if payment_method == "Cash on Delivery"
                else f"MC-{payment_method[:3].upper()}-{uuid.uuid4().hex[:8].upper()}"
            )
            cursor.execute(
                """
                INSERT INTO dbo.Payments
                    (OrderID, PaymentMethod, PaymentStatus, Amount, TransactionReference)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, payment_method, initial_pay_status, total_amount, tx_ref),
            )

            conn.commit()
            return self.GetOrderById(order_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def GetOrderById(self, order_id: int) -> Order:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(self.BASE_SELECT + " WHERE o.OrderID = ?", (order_id,))
            order = self._row_to_order(cursor, cursor.fetchone())
            if order is None:
                raise OrderException(f"Order with ID {order_id} not found.")
            return order
        finally:
            conn.close()

    def GetOrdersByCustomerId(self, customer_id: int):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                self.BASE_SELECT + " WHERE o.CustomerID = ? ORDER BY o.OrderDate DESC",
                (customer_id,),
            )
            rows = cursor.fetchall()
            return [self._row_to_order(cursor, r) for r in rows]
        finally:
            conn.close()

    def GetAllOrders(self, status_filter: str = None):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            if status_filter:
                cursor.execute(
                    self.BASE_SELECT
                    + " WHERE o.OrderStatus = ? ORDER BY o.OrderDate DESC",
                    (status_filter,),
                )
            else:
                cursor.execute(self.BASE_SELECT + " ORDER BY o.OrderDate DESC")
            rows = cursor.fetchall()
            return [self._row_to_order(cursor, r) for r in rows]
        finally:
            conn.close()

    def VerifyPrescription(self, order_id: int, prescription_status: str) -> Order:
        if prescription_status not in ("Verified", "Rejected"):
            raise OrderException("Prescription status must be 'Verified' or 'Rejected'.")

        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT OrderStatus, PrescriptionStatus FROM dbo.Orders WHERE OrderID = ?",
                (order_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise OrderException(f"Order with ID {order_id} not found.")
            current_status, current_rx = row[0], row[1]

            if current_rx == "Not Required":
                raise OrderException("This order does not require prescription verification.")

            cursor.execute(
                "UPDATE dbo.Orders SET PrescriptionStatus = ? WHERE OrderID = ?",
                (prescription_status, order_id),
            )

            if prescription_status == "Rejected" and current_status not in ("Delivered", "Cancelled", "Rejected"):
                # Reject order and restore stock if already deducted
                if current_status in self.STOCK_DEDUCTED_STATUSES:
                    self._restore_stock(cursor, order_id)
                cursor.execute(
                    "UPDATE dbo.Orders SET OrderStatus = 'Rejected' WHERE OrderID = ?",
                    (order_id,),
                )
                cursor.execute(
                    "UPDATE dbo.Payments SET PaymentStatus = 'Refunded' WHERE OrderID = ? AND PaymentStatus = 'Paid'",
                    (order_id,),
                )

            conn.commit()
            return self.GetOrderById(order_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _deduct_stock(self, cursor, order_id: int):
        cursor.execute(
            """
            SELECT oi.MedicineID, oi.Quantity, m.MedicineName,
                   i.StockQuantity,
                   CASE WHEN i.ExpiryDate <= CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END AS IsExpired
            FROM dbo.OrderItems oi
            INNER JOIN dbo.Medicines m ON oi.MedicineID = m.MedicineID
            INNER JOIN dbo.Inventory i WITH (UPDLOCK, ROWLOCK) ON oi.MedicineID = i.MedicineID
            WHERE oi.OrderID = ?
            """,
            (order_id,),
        )
        rows = cursor.fetchall()
        for med_id, qty, med_name, stock_qty, is_expired in rows:
            if is_expired:
                raise ExpiredMedicineException(
                    f"Cannot confirm order: '{med_name}' has expired."
                )
            if stock_qty < qty:
                raise InsufficientStockException(
                    f"Cannot confirm order: insufficient stock for '{med_name}' (Available: {stock_qty}, Needed: {qty})."
                )
            cursor.execute(
                """
                UPDATE dbo.Inventory
                SET StockQuantity = StockQuantity - ?, LastUpdated = GETDATE()
                WHERE MedicineID = ?
                """,
                (qty, med_id),
            )

    def _restore_stock(self, cursor, order_id: int):
        cursor.execute(
            "SELECT MedicineID, Quantity FROM dbo.OrderItems WHERE OrderID = ?",
            (order_id,),
        )
        for med_id, qty in cursor.fetchall():
            cursor.execute(
                """
                UPDATE dbo.Inventory
                SET StockQuantity = StockQuantity + ?, LastUpdated = GETDATE()
                WHERE MedicineID = ?
                """,
                (qty, med_id),
            )

    def UpdateOrderStatus(self, order_id: int, new_status: str) -> Order:
        if new_status not in self.VALID_STATUSES:
            raise OrderException(f"Invalid order status '{new_status}'.")

        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT OrderStatus, PrescriptionStatus FROM dbo.Orders WHERE OrderID = ?",
                (order_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise OrderException(f"Order with ID {order_id} not found.")

            current_status, rx_status = row[0], row[1]
            if current_status == new_status:
                return self.GetOrderById(order_id)

            allowed = self.ALLOWED_TRANSITIONS.get(current_status, set())
            if new_status not in allowed:
                raise OrderException(
                    f"Cannot transition order from '{current_status}' to '{new_status}'."
                )

            if new_status in self.STOCK_DEDUCTED_STATUSES and rx_status not in (
                "Not Required",
                "Verified",
            ):
                raise PrescriptionRequiredException(
                    "Prescription must be verified before confirming or dispensing this order."
                )

            # Transactional stock deduction when confirming an order
            if (
                current_status not in self.STOCK_DEDUCTED_STATUSES
                and new_status in self.STOCK_DEDUCTED_STATUSES
            ):
                self._deduct_stock(cursor, order_id)

            # Transactional stock restoration if a confirmed/preparing order is cancelled
            if (
                current_status in self.STOCK_DEDUCTED_STATUSES
                and new_status in ("Cancelled", "Rejected")
            ):
                self._restore_stock(cursor, order_id)

            if new_status in ("Cancelled", "Rejected"):
                cursor.execute(
                    """
                    UPDATE dbo.Payments
                    SET PaymentStatus = 'Refunded'
                    WHERE OrderID = ? AND PaymentStatus = 'Paid'
                    """,
                    (order_id,),
                )

            cursor.execute(
                "UPDATE dbo.Orders SET OrderStatus = ? WHERE OrderID = ?",
                (new_status, order_id),
            )

            conn.commit()
            return self.GetOrderById(order_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def CancelOrder(self, order_id: int, user_id: int, role: str) -> Order:
        order = self.GetOrderById(order_id)
        if role != "Admin" and order.CustomerID != user_id:
            raise OrderException("You are not authorized to cancel this order.")

        if role != "Admin" and order.OrderStatus not in ("Pending", "Confirmed"):
            raise OrderException(
                f"Order cannot be cancelled once it is '{order.OrderStatus}'."
            )

        return self.UpdateOrderStatus(order_id, "Cancelled")
