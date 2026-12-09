from entity.User import User
from dao.abstract.IUserService import IUserService
from exception.AuthenticationException import AuthenticationException
from exception.UserNotFoundException import UserNotFoundException
from util.DBConnUtil import DBConnUtil
from util.SecurityUtil import SecurityUtil


class UserServiceImpl(IUserService):
    """SQL Server DAO implementation for Users (Customers & Admins)."""

    def _row_to_user(self, row):
        if row is None:
            return None
        return User(
            UserID=row[0],
            FirstName=row[1],
            LastName=row[2],
            Email=row[3],
            PhoneNumber=row[4],
            Address=row[5],
            Username=row[6],
            PasswordHash=row[7],
            Role=row[8],
            PharmacyID=row[9],
            RegistrationDate=row[10],
        )

    def GetUserById(self, user_id: int):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT UserID, FirstName, LastName, Email, PhoneNumber, Address,
                       Username, PasswordHash, Role, PharmacyID, RegistrationDate
                FROM dbo.Users
                WHERE UserID = ?
                """,
                (user_id,),
            )
            user = self._row_to_user(cursor.fetchone())
            if user is None:
                raise UserNotFoundException(f"User with ID {user_id} not found.")
            return user
        finally:
            conn.close()

    def GetUserByUsername(self, username: str):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT UserID, FirstName, LastName, Email, PhoneNumber, Address,
                       Username, PasswordHash, Role, PharmacyID, RegistrationDate
                FROM dbo.Users
                WHERE Username = ? OR Email = ?
                """,
                (username, username),
            )
            return self._row_to_user(cursor.fetchone())
        finally:
            conn.close()

    def Authenticate(self, username: str, password: str) -> User:
        user = self.GetUserByUsername(username)
        if user is None or not user.Authenticate(password):
            raise AuthenticationException("Invalid username/email or password.")
        return user

    def RegisterUser(self, user: User, raw_password: str) -> User:
        password_hash = SecurityUtil.hash_password(raw_password)
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM dbo.Users WHERE Username = ? OR Email = ?",
                (user.Username, user.Email),
            )
            if cursor.fetchone()[0] > 0:
                raise ValueError("Username or email is already registered.")

            cursor.execute(
                """
                INSERT INTO dbo.Users
                    (FirstName, LastName, Email, PhoneNumber, Address, Username, PasswordHash, Role, PharmacyID)
                OUTPUT INSERTED.UserID, INSERTED.RegistrationDate
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user.FirstName,
                    user.LastName,
                    user.Email,
                    user.PhoneNumber,
                    user.Address,
                    user.Username,
                    password_hash,
                    user.Role,
                    user.PharmacyID,
                ),
            )
            inserted = cursor.fetchone()
            conn.commit()
            user.UserID = inserted[0]
            user.RegistrationDate = inserted[1]
            user.PasswordHash = password_hash
            return user
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def UpdateUserProfile(self, user: User) -> User:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.Users
                SET FirstName = ?,
                    LastName = ?,
                    Email = ?,
                    PhoneNumber = ?,
                    Address = ?
                WHERE UserID = ?
                """,
                (
                    user.FirstName,
                    user.LastName,
                    user.Email,
                    user.PhoneNumber,
                    user.Address,
                    user.UserID,
                ),
            )
            if cursor.rowcount == 0:
                raise UserNotFoundException(f"User with ID {user.UserID} not found.")
            conn.commit()
            return self.GetUserById(user.UserID)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def GetAllCustomers(self):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT UserID, FirstName, LastName, Email, PhoneNumber, Address,
                       Username, PasswordHash, Role, PharmacyID, RegistrationDate
                FROM dbo.Users
                WHERE Role = 'Customer'
                ORDER BY RegistrationDate DESC
                """
            )
            return [self._row_to_user(row) for row in cursor.fetchall()]
        finally:
            conn.close()
