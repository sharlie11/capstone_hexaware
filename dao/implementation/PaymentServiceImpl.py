from dao.abstract.IPaymentService import IPaymentService
from entity.Payment import Payment
from exception.OrderException import OrderException
from util.DBConnUtil import DBConnUtil


class PaymentServiceImpl(IPaymentService):
    VALID_PAYMENT_STATUSES = {"Pending", "Paid", "Failed", "Refunded"}

    def _row_to_payment(self, row) -> Payment:
        if row is None:
            return None
        return Payment(
            PaymentID=row[0],
            OrderID=row[1],
            PaymentMethod=row[2],
            PaymentStatus=row[3],
            Amount=row[4],
            TransactionReference=row[5],
            PaymentDate=row[6],
        )

    def GetPaymentByOrderId(self, order_id: int) -> Payment:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT PaymentID, OrderID, PaymentMethod, PaymentStatus,
                       Amount, TransactionReference, PaymentDate
                FROM dbo.Payments
                WHERE OrderID = ?
                """,
                (order_id,),
            )
            payment = self._row_to_payment(cursor.fetchone())
            if payment is None:
                raise OrderException(f"Payment record for Order ID {order_id} not found.")
            return payment
        finally:
            conn.close()

    def UpdatePaymentStatus(self, order_id: int, payment_status: str) -> Payment:
        if payment_status not in self.VALID_PAYMENT_STATUSES:
            raise OrderException(f"Invalid payment status '{payment_status}'.")

        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.Payments
                SET PaymentStatus = ?, PaymentDate = GETDATE()
                WHERE OrderID = ?
                """,
                (payment_status, order_id),
            )
            if cursor.rowcount == 0:
                raise OrderException(f"Payment record for Order ID {order_id} not found.")
            conn.commit()
            return self.GetPaymentByOrderId(order_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
