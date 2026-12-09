from abc import ABC, abstractmethod


class IInventoryService(ABC):
    @abstractmethod
    def GetAllInventory(self):
        pass

    @abstractmethod
    def GetInventoryByMedicineId(self, medicine_id: int):
        pass

    @abstractmethod
    def UpdateInventory(
        self,
        medicine_id: int,
        stock_quantity: int,
        reorder_level: int,
        batch_number: str,
        expiry_date: str,
    ):
        pass

    @abstractmethod
    def GetLowStockItems(self):
        pass

    @abstractmethod
    def GetExpiredItems(self):
        pass
