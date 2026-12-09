class Medicine:
    def __init__(
        self,
        MedicineID,
        PharmacyID,
        CategoryID,
        MedicineName,
        Brand,
        GenericName,
        DosageForm,
        Strength,
        Description,
        Price,
        RequiresPrescription=False,
        ImagePath=None,
        IsActive=True,
        CreatedAt=None,
        CategoryName=None,
        PharmacyName=None,
        StockQuantity=0,
        ReorderLevel=15,
        BatchNumber=None,
        ExpiryDate=None,
        IsExpired=False,
    ):
        self.MedicineID = MedicineID
        self.PharmacyID = PharmacyID
        self.CategoryID = CategoryID
        self.MedicineName = MedicineName
        self.Brand = Brand
        self.GenericName = GenericName
        self.DosageForm = DosageForm
        self.Strength = Strength
        self.Description = Description
        self.Price = float(Price) if Price is not None else 0.0
        self.RequiresPrescription = bool(RequiresPrescription)
        self.ImagePath = ImagePath
        self.IsActive = bool(IsActive)
        self.CreatedAt = CreatedAt
        self.CategoryName = CategoryName
        self.PharmacyName = PharmacyName
        self.StockQuantity = int(StockQuantity) if StockQuantity is not None else 0
        self.ReorderLevel = int(ReorderLevel) if ReorderLevel is not None else 15
        self.BatchNumber = BatchNumber
        self.ExpiryDate = ExpiryDate
        self.IsExpired = bool(IsExpired)

    def to_dict(self) -> dict:
        return {
            "MedicineID": self.MedicineID,
            "PharmacyID": self.PharmacyID,
            "CategoryID": self.CategoryID,
            "MedicineName": self.MedicineName,
            "Brand": self.Brand,
            "GenericName": self.GenericName,
            "DosageForm": self.DosageForm,
            "Strength": self.Strength,
            "Description": self.Description,
            "Price": round(self.Price, 2),
            "RequiresPrescription": self.RequiresPrescription,
            "ImagePath": self.ImagePath,
            "IsActive": self.IsActive,
            "CreatedAt": str(self.CreatedAt) if self.CreatedAt else None,
            "CategoryName": self.CategoryName,
            "PharmacyName": self.PharmacyName,
            "StockQuantity": self.StockQuantity,
            "ReorderLevel": self.ReorderLevel,
            "BatchNumber": self.BatchNumber,
            "ExpiryDate": str(self.ExpiryDate) if self.ExpiryDate else None,
            "IsExpired": self.IsExpired,
        }

    def __str__(self):
        return (
            f"Medicine ID: {self.MedicineID}, "
            f"Name: {self.MedicineName}, "
            f"Brand: {self.Brand}, "
            f"Price: {self.Price}, "
            f"Stock: {self.StockQuantity}"
        )
