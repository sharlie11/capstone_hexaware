class Pharmacy:
    def __init__(
        self,
        PharmacyID,
        PharmacyName,
        LicenseNumber,
        Email,
        PhoneNumber,
        Address,
        City,
        IsActive=True,
        CreatedAt=None,
    ):
        self.PharmacyID = PharmacyID
        self.PharmacyName = PharmacyName
        self.LicenseNumber = LicenseNumber
        self.Email = Email
        self.PhoneNumber = PhoneNumber
        self.Address = Address
        self.City = City
        self.IsActive = bool(IsActive)
        self.CreatedAt = CreatedAt

    def to_dict(self) -> dict:
        return {
            "PharmacyID": self.PharmacyID,
            "PharmacyName": self.PharmacyName,
            "LicenseNumber": self.LicenseNumber,
            "Email": self.Email,
            "PhoneNumber": self.PhoneNumber,
            "Address": self.Address,
            "City": self.City,
            "IsActive": self.IsActive,
            "CreatedAt": str(self.CreatedAt) if self.CreatedAt else None,
        }

    def __str__(self):
        return f"Pharmacy ID: {self.PharmacyID}, Name: {self.PharmacyName}, City: {self.City}"
