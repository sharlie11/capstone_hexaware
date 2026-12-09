from abc import ABC, abstractmethod
from entity.Medicine import Medicine


class IMedicineService(ABC):
    @abstractmethod
    def GetMedicineById(self, medicine_id: int):
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def AddMedicine(self, medicine: Medicine):
        pass

    @abstractmethod
    def UpdateMedicine(self, medicine: Medicine):
        pass

    @abstractmethod
    def DeleteMedicine(self, medicine_id: int):
        pass
