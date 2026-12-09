from abc import ABC, abstractmethod
from entity.Category import Category


class ICategoryService(ABC):
    @abstractmethod
    def GetAllCategories(self):
        pass

    @abstractmethod
    def AddCategory(self, category: Category):
        pass
