from abc import ABC, abstractmethod


class IMongoSyncService(ABC):
    @abstractmethod
    def CheckConnections(self) -> dict:
        pass

    @abstractmethod
    def SyncAllToMongo(self) -> dict:
        pass
