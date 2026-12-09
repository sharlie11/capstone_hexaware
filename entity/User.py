from util.SecurityUtil import SecurityUtil


class User:
    def __init__(
        self,
        UserID,
        FirstName,
        LastName,
        Email,
        PhoneNumber,
        Address,
        Username,
        PasswordHash,
        Role="Customer",
        PharmacyID=None,
        RegistrationDate=None,
    ):
        self.UserID = UserID
        self.FirstName = FirstName
        self.LastName = LastName
        self.Email = Email
        self.PhoneNumber = PhoneNumber
        self.Address = Address
        self.Username = Username
        self.PasswordHash = PasswordHash
        self.Role = Role
        self.PharmacyID = PharmacyID
        self.RegistrationDate = RegistrationDate

    def Authenticate(self, password: str) -> bool:
        return SecurityUtil.verify_password(password, self.PasswordHash)

    def to_dict(self) -> dict:
        return {
            "UserID": self.UserID,
            "FirstName": self.FirstName,
            "LastName": self.LastName,
            "Email": self.Email,
            "PhoneNumber": self.PhoneNumber,
            "Address": self.Address,
            "Username": self.Username,
            "Role": self.Role,
            "PharmacyID": self.PharmacyID,
            "RegistrationDate": str(self.RegistrationDate) if self.RegistrationDate else None,
        }

    def __str__(self):
        return (
            f"User ID: {self.UserID}, "
            f"Name: {self.FirstName} {self.LastName}, "
            f"Username: {self.Username}, "
            f"Role: {self.Role}"
        )
