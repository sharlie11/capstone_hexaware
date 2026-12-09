class OrderItem:
    def __init__(
        self,
        OrderItemID,
        OrderID,
        MedicineID,
        Quantity,
        UnitPrice,
        Subtotal,
        MedicineName=None,
        Brand=None,
        RequiresPrescription=False,
    ):
        self.OrderItemID = OrderItemID
        self.OrderID = OrderID
        self.MedicineID = MedicineID
        self.Quantity = int(Quantity)
        self.UnitPrice = float(UnitPrice)
        self.Subtotal = float(Subtotal)
        self.MedicineName = MedicineName
        self.Brand = Brand
        self.RequiresPrescription = bool(RequiresPrescription)

    def to_dict(self) -> dict:
        return {
            "OrderItemID": self.OrderItemID,
            "OrderID": self.OrderID,
            "MedicineID": self.MedicineID,
            "Quantity": self.Quantity,
            "UnitPrice": round(self.UnitPrice, 2),
            "Subtotal": round(self.Subtotal, 2),
            "MedicineName": self.MedicineName,
            "Brand": self.Brand,
            "RequiresPrescription": self.RequiresPrescription,
        }
