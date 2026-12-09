class Inventory:
    def __init__(
        self,
        InventoryID,
        MedicineID,
        StockQuantity,
        ReorderLevel,
        BatchNumber,
        ExpiryDate,
        LastUpdated=None,
        MedicineName=None,
        Brand=None,
        IsExpired=False,
    ):
        self.InventoryID = InventoryID
        self.MedicineID = MedicineID
        self.StockQuantity = int(StockQuantity)
        self.ReorderLevel = int(ReorderLevel)
        self.BatchNumber = BatchNumber
        self.ExpiryDate = ExpiryDate
        self.LastUpdated = LastUpdated
        self.MedicineName = MedicineName
        self.Brand = Brand
        self.IsExpired = bool(IsExpired)

    def to_dict(self) -> dict:
        return {
            "InventoryID": self.InventoryID,
            "MedicineID": self.MedicineID,
            "StockQuantity": self.StockQuantity,
            "ReorderLevel": self.ReorderLevel,
            "BatchNumber": self.BatchNumber,
            "ExpiryDate": str(self.ExpiryDate) if self.ExpiryDate else None,
            "LastUpdated": str(self.LastUpdated) if self.LastUpdated else None,
            "MedicineName": self.MedicineName,
            "Brand": self.Brand,
            "IsExpired": self.IsExpired,
            "IsLowStock": self.StockQuantity <= self.ReorderLevel,
        }

    def __str__(self):
        return (
            f"Inventory ID: {self.InventoryID}, "
            f"Medicine ID: {self.MedicineID}, "
            f"Stock: {self.StockQuantity}, "
            f"Expiry: {self.ExpiryDate}"
        )
