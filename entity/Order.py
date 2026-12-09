class Order:
    def __init__(
        self,
        OrderID,
        CustomerID,
        PharmacyID,
        OrderDate,
        TotalAmount,
        OrderStatus,
        DeliveryAddress,
        PrescriptionPath=None,
        PrescriptionStatus="Not Required",
        Notes=None,
        CustomerName=None,
        CustomerEmail=None,
        CustomerPhone=None,
        PaymentMethod=None,
        PaymentStatus=None,
        Items=None,
    ):
        self.OrderID = OrderID
        self.CustomerID = CustomerID
        self.PharmacyID = PharmacyID
        self.OrderDate = OrderDate
        self.TotalAmount = float(TotalAmount) if TotalAmount is not None else 0.0
        self.OrderStatus = OrderStatus
        self.DeliveryAddress = DeliveryAddress
        self.PrescriptionPath = PrescriptionPath
        self.PrescriptionStatus = PrescriptionStatus
        self.Notes = Notes
        self.CustomerName = CustomerName
        self.CustomerEmail = CustomerEmail
        self.CustomerPhone = CustomerPhone
        self.PaymentMethod = PaymentMethod
        self.PaymentStatus = PaymentStatus
        self.Items = Items or []

    def to_dict(self) -> dict:
        return {
            "OrderID": self.OrderID,
            "CustomerID": self.CustomerID,
            "PharmacyID": self.PharmacyID,
            "OrderDate": str(self.OrderDate) if self.OrderDate else None,
            "TotalAmount": round(self.TotalAmount, 2),
            "OrderStatus": self.OrderStatus,
            "DeliveryAddress": self.DeliveryAddress,
            "PrescriptionPath": self.PrescriptionPath,
            "PrescriptionStatus": self.PrescriptionStatus,
            "Notes": self.Notes,
            "CustomerName": self.CustomerName,
            "CustomerEmail": self.CustomerEmail,
            "CustomerPhone": self.CustomerPhone,
            "PaymentMethod": self.PaymentMethod,
            "PaymentStatus": self.PaymentStatus,
            "Items": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.Items],
        }

    def __str__(self):
        return (
            f"Order ID: {self.OrderID}, "
            f"Customer ID: {self.CustomerID}, "
            f"Total: {self.TotalAmount}, "
            f"Status: {self.OrderStatus}"
        )
