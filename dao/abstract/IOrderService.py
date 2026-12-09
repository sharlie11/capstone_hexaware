from abc import ABC, abstractmethod


class IOrderService(ABC):
    @abstractmethod
    def CreateOrder(
        self,
        customer_id: int,
        items: list,
        delivery_address: str,
        payment_method: str,
        prescription_path: str = None,
        notes: str = None,
    ):
        pass

    @abstractmethod
    def GetOrderById(self, order_id: int):
        pass

    @abstractmethod
    def GetOrdersByCustomerId(self, customer_id: int):
        pass

    @abstractmethod
    def GetAllOrders(self, status_filter: str = None):
        pass

    @abstractmethod
    def UpdateOrderStatus(self, order_id: int, new_status: str):
        pass

    @abstractmethod
    def VerifyPrescription(self, order_id: int, prescription_status: str):
        pass

    @abstractmethod
    def CancelOrder(self, order_id: int, user_id: int, role: str):
        pass
