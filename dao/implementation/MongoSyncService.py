from dao.abstract.IMongoSyncService import IMongoSyncService
from dao.implementation.CategoryServiceImpl import CategoryServiceImpl
from dao.implementation.InventoryServiceImpl import InventoryServiceImpl
from dao.implementation.MedicineServiceImpl import MedicineServiceImpl
from dao.implementation.OrderServiceImpl import OrderServiceImpl
from dao.implementation.PharmacyServiceImpl import PharmacyServiceImpl
from dao.implementation.UserServiceImpl import UserServiceImpl
from util.DBConnUtil import DBConnUtil
from util.MongoConnUtil import MongoConnUtil


class MongoSyncService(IMongoSyncService):
    """Checks SQL Server + MongoDB connectivity and mirrors records to MongoDB."""

    def CheckConnections(self) -> dict:
        status = {"sqlserver": "Disconnected", "mongodb": "Disconnected"}
        try:
            conn = DBConnUtil.get_connection()
            conn.cursor().execute("SELECT 1")
            conn.close()
            status["sqlserver"] = "Connected (MediCartDB)"
        except Exception as exc:
            status["sqlserver"] = f"Error: {exc}"

        try:
            db = MongoConnUtil.get_database()
            status["mongodb"] = f"Connected ({db.name})"
        except Exception as exc:
            status["mongodb"] = f"Unavailable: {exc}"

        return status

    def SyncAllToMongo(self) -> dict:
        db = MongoConnUtil.get_database()

        pharmacies = [p.to_dict() for p in PharmacyServiceImpl().GetAllPharmacies()]
        categories = [c.to_dict() for c in CategoryServiceImpl().GetAllCategories()]
        medicines = [
            m.to_dict()
            for m in MedicineServiceImpl().SearchMedicines(
                include_expired=True, include_inactive=True
            )
        ]
        inventory = [i.to_dict() for i in InventoryServiceImpl().GetAllInventory()]
        customers = [u.to_dict() for u in UserServiceImpl().GetAllCustomers()]
        orders = [o.to_dict() for o in OrderServiceImpl().GetAllOrders()]

        collections = {
            "pharmacies": ("PharmacyID", pharmacies),
            "categories": ("CategoryID", categories),
            "medicines": ("MedicineID", medicines),
            "inventory": ("InventoryID", inventory),
            "users": ("UserID", customers),
            "orders": ("OrderID", orders),
        }

        synced_counts = {}
        for col_name, (key_field, docs) in collections.items():
            col = db[col_name]
            for doc in docs:
                col.update_one({key_field: doc[key_field]}, {"$set": doc}, upsert=True)
            synced_counts[col_name] = len(docs)

        return synced_counts
