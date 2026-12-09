class MedicineNotFoundException(Exception):
    def __init__(self, message="Medicine not found"):
        self.message = message
        super().__init__(self.message)
