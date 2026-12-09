from dao.abstract.ICategoryService import ICategoryService
from entity.Category import Category
from util.DBConnUtil import DBConnUtil


class CategoryServiceImpl(ICategoryService):
    def GetAllCategories(self):
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT CategoryID, CategoryName, Description FROM dbo.Categories ORDER BY CategoryName"
            )
            return [Category(row[0], row[1], row[2]) for row in cursor.fetchall()]
        finally:
            conn.close()

    def AddCategory(self, category: Category) -> Category:
        conn = DBConnUtil.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO dbo.Categories (CategoryName, Description)
                OUTPUT INSERTED.CategoryID
                VALUES (?, ?)
                """,
                (category.CategoryName, category.Description),
            )
            category.CategoryID = cursor.fetchone()[0]
            conn.commit()
            return category
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
