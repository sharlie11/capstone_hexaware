class ExpiredMedicineException(Exception):
    def __init__(self, message="Expired medicines cannot be sold"):
        self.message = message
        super().__init__(self.message)
