from dao.abstract.IMedicineService import IMedicineService
from entity.Medicine import Medicine
from exception.MedicineNotFoundException import MedicineNotFoundException
from util.DBConnUtil import DBConnUtil


class MedicineServiceImpl(IMedicineService):
    """SQL Server DAO implementation for Medicines and joined catalog details."""

    BASE_SELECT = """
        SELECT
            m.MedicineID, m.PharmacyID, m.CategoryID, m.MedicineName, m.Brand,
            m.GenericName, m.DosageForm, m.Strength, m.Description, m.Price,
            m.RequiresPrescription, m.ImagePath, m.IsActive, m.CreatedAt,
            c.CategoryName, p.PharmacyName,
            ISNULL(i.StockQuantity, 0) AS StockQuantity,
            ISNULL(i.ReorderLevel, 15) AS ReorderLevel,
            i.BatchNumber, i.ExpiryDate,
            CASE WHEN i.ExpiryDate IS NOT NULL AND i.ExpiryDate <= CAST(GETDATE() AS DATE)
                 THEN 1 ELSE 0 END AS IsExpired
        FROM dbo.Medicines m
        INNER JOIN dbo.Categories c ON m.CategoryID = c.CategoryID
        INNER JOIN dbo.Pharmacies p ON m.PharmacyID = p.PharmacyID
        LEFT JOIN dbo.Inventory i ON m.MedicineID = i.MedicineID
    """

    def _row_to_medicine(self, row) -> Medicine:
        if row is None:
            return None
        return Medicine(
            MedicineID=row[0],
            PharmacyID=row[1],
            CategoryID=row[2],
            MedicineName=row[3],
            Brand=row[4],
            GenericName=row[5],
            DosageForm=row[6],
            Strength=row[7],
            Description=row[8],
            Price=row[9],
            RequiresPrescription=row[10],
            ImagePath=row[11],
            IsActive=row[12],
            CreatedAt=row[13],
            CategoryName=row[14],
            PharmacyName=row[15],
            StockQuantity=row[16],
            ReorderLevel=row[17],
            BatchNumber=row[18],
            ExpiryDate=row[19],
            IsExpired=row[20],
        )

    def GetMedicineById(self, medicine_id: int) -> Medicine:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                self.BASE_SELECT + " WHERE m.MedicineID = ?",
                (medicine_id,),
            )
            med = self._row_to_medicine(cursor.fetchone())
            if med is None:
                raise MedicineNotFoundException(f"Medicine with ID {medicine_id} not found.")
            return med
        finally:
            conn.close()

    def SearchMedicines(
        self,
        query: str = "",
        category_id: int = None,
        min_price: float = None,
        max_price: float = None,
        in_stock_only: bool = False,
        include_expired: bool = False,
        include_inactive: bool = False,
    ):
        conditions = []
        params = []

        if not include_inactive:
            conditions.append("m.IsActive = 1")

        if query:
            like = f"%{query.strip()}%"
            conditions.append(
                "(m.MedicineName LIKE ? OR m.Brand LIKE ? OR m.GenericName LIKE ? OR c.CategoryName LIKE ?)"
            )
            params.extend([like, like, like, like])

        if category_id:
            conditions.append("m.CategoryID = ?")
            params.append(category_id)

        if min_price is not None:
            conditions.append("m.Price >= ?")
            params.append(min_price)

        if max_price is not None:
            conditions.append("m.Price <= ?")
            params.append(max_price)

        if in_stock_only:
            conditions.append("ISNULL(i.StockQuantity, 0) > 0")

        if not include_expired:
            conditions.append("(i.ExpiryDate IS NULL OR i.ExpiryDate > CAST(GETDATE() AS DATE))")

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        sql = self.BASE_SELECT + where_clause + " ORDER BY m.MedicineName ASC"

        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, tuple(params))
            return [self._row_to_medicine(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def AddMedicine(self, medicine: Medicine) -> Medicine:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO dbo.Medicines
                    (PharmacyID, CategoryID, MedicineName, Brand, GenericName,
                     DosageForm, Strength, Description, Price, RequiresPrescription,
                     ImagePath, IsActive)
                OUTPUT INSERTED.MedicineID
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    medicine.PharmacyID,
                    medicine.CategoryID,
                    medicine.MedicineName,
                    medicine.Brand,
                    medicine.GenericName,
                    medicine.DosageForm,
                    medicine.Strength,
                    medicine.Description,
                    medicine.Price,
                    1 if medicine.RequiresPrescription else 0,
                    medicine.ImagePath or "/assets/medicines/tablet.svg",
                    1 if medicine.IsActive else 0,
                ),
            )
            med_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO dbo.Inventory (MedicineID, StockQuantity, ReorderLevel, BatchNumber, ExpiryDate)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    med_id,
                    max(0, int(medicine.StockQuantity or 0)),
                    max(0, int(medicine.ReorderLevel or 15)),
                    medicine.BatchNumber or f"MC-B-{med_id:04d}",
                    medicine.ExpiryDate,
                ),
            )
            conn.commit()
            return self.GetMedicineById(med_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def UpdateMedicine(self, medicine: Medicine) -> Medicine:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.Medicines
                SET PharmacyID = ?,
                    CategoryID = ?,
                    MedicineName = ?,
                    Brand = ?,
                    GenericName = ?,
                    DosageForm = ?,
                    Strength = ?,
                    Description = ?,
                    Price = ?,
                    RequiresPrescription = ?,
                    ImagePath = COALESCE(?, ImagePath),
                    IsActive = ?
                WHERE MedicineID = ?
                """,
                (
                    medicine.PharmacyID,
                    medicine.CategoryID,
                    medicine.MedicineName,
                    medicine.Brand,
                    medicine.GenericName,
                    medicine.DosageForm,
                    medicine.Strength,
                    medicine.Description,
                    medicine.Price,
                    1 if medicine.RequiresPrescription else 0,
                    medicine.ImagePath,
                    1 if medicine.IsActive else 0,
                    medicine.MedicineID,
                ),
            )
            if cursor.rowcount == 0:
                raise MedicineNotFoundException(
                    f"Medicine with ID {medicine.MedicineID} not found."
                )
            conn.commit()
            return self.GetMedicineById(medicine.MedicineID)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def DeleteMedicine(self, medicine_id: int) -> bool:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            # If referenced in OrderItems, perform soft delete to preserve order history
            cursor.execute(
                "SELECT COUNT(*) FROM dbo.OrderItems WHERE MedicineID = ?",
                (medicine_id,),
            )
            has_orders = cursor.fetchone()[0] > 0

            if has_orders:
                cursor.execute(
                    "UPDATE dbo.Medicines SET IsActive = 0 WHERE MedicineID = ?",
                    (medicine_id,),
                )
            else:
                cursor.execute(
                    "DELETE FROM dbo.Medicines WHERE MedicineID = ?",
                    (medicine_id,),
                )

            if cursor.rowcount == 0:
                raise MedicineNotFoundException(f"Medicine with ID {medicine_id} not found.")
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
