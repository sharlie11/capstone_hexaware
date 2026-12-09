class Category:
    def __init__(self, CategoryID, CategoryName, Description=None):
        self.CategoryID = CategoryID
        self.CategoryName = CategoryName
        self.Description = Description

    def to_dict(self) -> dict:
        return {
            "CategoryID": self.CategoryID,
            "CategoryName": self.CategoryName,
            "Description": self.Description,
        }

    def __str__(self):
        return f"Category ID: {self.CategoryID}, Name: {self.CategoryName}"
