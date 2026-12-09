from abc import ABC, abstractmethod
from entity.User import User


class IUserService(ABC):
    @abstractmethod
    def GetUserById(self, user_id: int):
        pass

    @abstractmethod
    def GetUserByUsername(self, username: str):
        pass

    @abstractmethod
    def RegisterUser(self, user: User, raw_password: str):
        pass

    @abstractmethod
    def UpdateUserProfile(self, user: User):
        pass

    @abstractmethod
    def GetAllCustomers(self):
        pass
