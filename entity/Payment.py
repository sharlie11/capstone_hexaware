class Payment:
    def __init__(
        self,
        PaymentID,
        OrderID,
        PaymentMethod,
        PaymentStatus,
        Amount,
        TransactionReference=None,
        PaymentDate=None,
    ):
        self.PaymentID = PaymentID
        self.OrderID = OrderID
        self.PaymentMethod = PaymentMethod
        self.PaymentStatus = PaymentStatus
        self.Amount = float(Amount)
        self.TransactionReference = TransactionReference
        self.PaymentDate = PaymentDate

    def to_dict(self) -> dict:
        return {
            "PaymentID": self.PaymentID,
            "OrderID": self.OrderID,
            "PaymentMethod": self.PaymentMethod,
            "PaymentStatus": self.PaymentStatus,
            "Amount": round(self.Amount, 2),
            "TransactionReference": self.TransactionReference,
            "PaymentDate": str(self.PaymentDate) if self.PaymentDate else None,
        }
