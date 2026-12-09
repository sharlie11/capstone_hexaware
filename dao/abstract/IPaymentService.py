from abc import ABC, abstractmethod


class IPaymentService(ABC):
    @abstractmethod
    def GetPaymentByOrderId(self, order_id: int):
        pass

    @abstractmethod
    def UpdatePaymentStatus(self, order_id: int, payment_status: str):
        pass
