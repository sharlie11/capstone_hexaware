from dao.abstract.IReportService import IReportService
from util.DBConnUtil import DBConnUtil


class ReportServiceImpl(IReportService):
    """SQL Server DAO implementation for Pharmacy Admin Dashboard & Reports."""

    def GetDashboardSummary(self) -> dict:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM dbo.Medicines WHERE IsActive = 1")
            total_medicines = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM dbo.Orders")
            total_orders = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE Role = 'Customer'")
            total_customers = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT ISNULL(SUM(TotalAmount), 0)
                FROM dbo.Orders
                WHERE OrderStatus NOT IN ('Cancelled', 'Rejected')
                """
            )
            total_revenue = float(cursor.fetchone()[0])

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM dbo.Inventory i
                INNER JOIN dbo.Medicines m ON i.MedicineID = m.MedicineID
                WHERE m.IsActive = 1 AND i.StockQuantity <= i.ReorderLevel
                """
            )
            low_stock_count = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM dbo.Inventory i
                INNER JOIN dbo.Medicines m ON i.MedicineID = m.MedicineID
                WHERE m.IsActive = 1 AND i.ExpiryDate <= CAST(GETDATE() AS DATE)
                """
            )
            expired_count = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM dbo.Orders WHERE OrderStatus = 'Pending'"
            )
            pending_orders = cursor.fetchone()[0]

            return {
                "total_medicines": total_medicines,
                "total_orders": total_orders,
                "total_customers": total_customers,
                "total_revenue": round(total_revenue, 2),
                "low_stock_count": low_stock_count,
                "expired_count": expired_count,
                "pending_orders": pending_orders,
            }
        finally:
            conn.close()

    def GetDailySalesReport(self, days: int = 14) -> list:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    CONVERT(VARCHAR(10), OrderDate, 23) AS SaleDate,
                    COUNT(*) AS OrderCount,
                    ISNULL(SUM(TotalAmount), 0) AS Revenue
                FROM dbo.Orders
                WHERE OrderStatus NOT IN ('Cancelled', 'Rejected')
                  AND OrderDate >= DATEADD(DAY, -?, CAST(GETDATE() AS DATE))
                GROUP BY CONVERT(VARCHAR(10), OrderDate, 23)
                ORDER BY SaleDate DESC
                """,
                (days,),
            )
            return [
                {
                    "date": r[0],
                    "orders": int(r[1]),
                    "revenue": round(float(r[2]), 2),
                }
                for r in cursor.fetchall()
            ]
        finally:
            conn.close()

    def GetMonthlySalesReport(self, months: int = 12) -> list:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    FORMAT(OrderDate, 'yyyy-MM') AS SaleMonth,
                    COUNT(*) AS OrderCount,
                    ISNULL(SUM(TotalAmount), 0) AS Revenue
                FROM dbo.Orders
                WHERE OrderStatus NOT IN ('Cancelled', 'Rejected')
                  AND OrderDate >= DATEADD(MONTH, -?, DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1))
                GROUP BY FORMAT(OrderDate, 'yyyy-MM')
                ORDER BY SaleMonth ASC
                """,
                (months,),
            )
            return [
                {
                    "month": r[0],
                    "orders": int(r[1]),
                    "revenue": round(float(r[2]), 2),
                }
                for r in cursor.fetchall()
            ]
        finally:
            conn.close()

    def GetTopOrderedMedicines(self, limit: int = 10) -> list:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT TOP (?)
                    m.MedicineID,
                    m.MedicineName,
                    m.Brand,
                    SUM(oi.Quantity) AS UnitsSold,
                    SUM(oi.Subtotal) AS TotalRevenue
                FROM dbo.OrderItems oi
                INNER JOIN dbo.Orders o ON oi.OrderID = o.OrderID
                INNER JOIN dbo.Medicines m ON oi.MedicineID = m.MedicineID
                WHERE o.OrderStatus NOT IN ('Cancelled', 'Rejected')
                GROUP BY m.MedicineID, m.MedicineName, m.Brand
                ORDER BY UnitsSold DESC, TotalRevenue DESC
                """,
                (limit,),
            )
            return [
                {
                    "medicine_id": r[0],
                    "medicine_name": r[1],
                    "brand": r[2],
                    "units_sold": int(r[3]),
                    "revenue": round(float(r[4]), 2),
                }
                for r in cursor.fetchall()
            ]
        finally:
            conn.close()

    def GetInventoryReport(self) -> dict:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    m.MedicineID, m.MedicineName, m.Brand, c.CategoryName,
                    m.Price, i.StockQuantity, i.ReorderLevel, i.BatchNumber, i.ExpiryDate,
                    CASE WHEN i.ExpiryDate <= CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END AS IsExpired,
                    CASE WHEN i.StockQuantity <= i.ReorderLevel THEN 1 ELSE 0 END AS IsLowStock
                FROM dbo.Inventory i
                INNER JOIN dbo.Medicines m ON i.MedicineID = m.MedicineID
                INNER JOIN dbo.Categories c ON m.CategoryID = c.CategoryID
                WHERE m.IsActive = 1
                ORDER BY m.MedicineName ASC
                """
            )
            all_items = []
            low_stock = []
            expired = []
            for r in cursor.fetchall():
                item = {
                    "medicine_id": r[0],
                    "medicine_name": r[1],
                    "brand": r[2],
                    "category": r[3],
                    "price": round(float(r[4]), 2),
                    "stock_quantity": int(r[5]),
                    "reorder_level": int(r[6]),
                    "batch_number": r[7],
                    "expiry_date": str(r[8]),
                    "is_expired": bool(r[9]),
                    "is_low_stock": bool(r[10]),
                    "stock_value": round(float(r[4]) * int(r[5]), 2),
                }
                all_items.append(item)
                if item["is_low_stock"]:
                    low_stock.append(item)
                if item["is_expired"]:
                    expired.append(item)

            return {
                "inventory": all_items,
                "low_stock": low_stock,
                "expired": expired,
                "total_stock_value": round(sum(x["stock_value"] for x in all_items), 2),
            }
        finally:
            conn.close()
