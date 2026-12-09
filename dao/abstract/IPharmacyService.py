from abc import ABC, abstractmethod


class IPharmacyService(ABC):
    @abstractmethod
    def GetAllPharmacies(self):
        pass

    @abstractmethod
    def GetPharmacyById(self, pharmacy_id: int):
        pass
