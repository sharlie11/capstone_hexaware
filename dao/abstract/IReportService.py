from abc import ABC, abstractmethod


class IReportService(ABC):
    @abstractmethod
    def GetDashboardSummary(self):
        pass

    @abstractmethod
    def GetDailySalesReport(self, days: int = 14):
        pass

    @abstractmethod
    def GetMonthlySalesReport(self, months: int = 12):
        pass

    @abstractmethod
    def GetTopOrderedMedicines(self, limit: int = 10):
        pass

    @abstractmethod
    def GetInventoryReport(self):
        pass
