from dao.abstract.IPharmacyService import IPharmacyService
from entity.Pharmacy import Pharmacy
from util.DBConnUtil import DBConnUtil


class PharmacyServiceImpl(IPharmacyService):
    def _row_to_pharmacy(self, row):
        if row is None:
            return None
        return Pharmacy(
            PharmacyID=row[0],
            PharmacyName=row[1],
            LicenseNumber=row[2],
            Email=row[3],
            PhoneNumber=row[4],
            Address=row[5],
            City=row[6],
            IsActive=row[7],
            CreatedAt=row[8],
        )

    def GetAllPharmacies(self):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT PharmacyID, PharmacyName, LicenseNumber, Email, PhoneNumber,
                       Address, City, IsActive, CreatedAt
                FROM dbo.Pharmacies
                WHERE IsActive = 1
                ORDER BY PharmacyName
                """
            )
            return [self._row_to_pharmacy(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def GetPharmacyById(self, pharmacy_id: int):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT PharmacyID, PharmacyName, LicenseNumber, Email, PhoneNumber,
                       Address, City, IsActive, CreatedAt
                FROM dbo.Pharmacies
                WHERE PharmacyID = ?
                """,
                (pharmacy_id,),
            )
            return self._row_to_pharmacy(cursor.fetchone())
        finally:
            conn.close()
