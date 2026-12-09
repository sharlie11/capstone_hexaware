from dao.abstract.IInventoryService import IInventoryService
from entity.Inventory import Inventory
from exception.MedicineNotFoundException import MedicineNotFoundException
from util.DBConnUtil import DBConnUtil


class InventoryServiceImpl(IInventoryService):
    """SQL Server DAO implementation for Inventory tracking, low-stock & expiry alerts."""

    BASE_SELECT = """
        SELECT
            i.InventoryID, i.MedicineID, i.StockQuantity, i.ReorderLevel,
            i.BatchNumber, i.ExpiryDate, i.LastUpdated,
            m.MedicineName, m.Brand,
            CASE WHEN i.ExpiryDate <= CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END AS IsExpired
        FROM dbo.Inventory i
        INNER JOIN dbo.Medicines m ON i.MedicineID = m.MedicineID
        WHERE m.IsActive = 1
    """

    def _row_to_inventory(self, row) -> Inventory:
        if row is None:
            return None
        return Inventory(
            InventoryID=row[0],
            MedicineID=row[1],
            StockQuantity=row[2],
            ReorderLevel=row[3],
            BatchNumber=row[4],
            ExpiryDate=row[5],
            LastUpdated=row[6],
            MedicineName=row[7],
            Brand=row[8],
            IsExpired=row[9],
        )

    def GetAllInventory(self):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(self.BASE_SELECT + " ORDER BY m.MedicineName ASC")
            return [self._row_to_inventory(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def GetInventoryByMedicineId(self, medicine_id: int) -> Inventory:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                self.BASE_SELECT + " AND i.MedicineID = ?",
                (medicine_id,),
            )
            inv = self._row_to_inventory(cursor.fetchone())
            if inv is None:
                raise MedicineNotFoundException(
                    f"Inventory for Medicine ID {medicine_id} not found."
                )
            return inv
        finally:
            conn.close()

    def UpdateInventory(
        self,
        medicine_id: int,
        stock_quantity: int,
        reorder_level: int,
        batch_number: str,
        expiry_date: str,
    ) -> Inventory:
        if stock_quantity < 0 or reorder_level < 0:
            raise ValueError("Stock quantity and reorder level must be non-negative.")

        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.Inventory
                SET StockQuantity = ?,
                    ReorderLevel = ?,
                    BatchNumber = ?,
                    ExpiryDate = ?,
                    LastUpdated = GETDATE()
                WHERE MedicineID = ?
                """,
                (stock_quantity, reorder_level, batch_number, expiry_date, medicine_id),
            )
            if cursor.rowcount == 0:
                raise MedicineNotFoundException(
                    f"Inventory record for Medicine ID {medicine_id} not found."
                )
            conn.commit()
            return self.GetInventoryByMedicineId(medicine_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def GetLowStockItems(self):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                self.BASE_SELECT
                + " AND i.StockQuantity <= i.ReorderLevel ORDER BY i.StockQuantity ASC"
            )
            return [self._row_to_inventory(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def GetExpiredItems(self):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                self.BASE_SELECT
                + " AND i.ExpiryDate <= CAST(GETDATE() AS DATE) ORDER BY i.ExpiryDate ASC"
            )
            return [self._row_to_inventory(row) for row in cursor.fetchall()]
        finally:
            conn.close()
