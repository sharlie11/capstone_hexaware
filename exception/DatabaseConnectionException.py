class DatabaseConnectionException(Exception):
    def __init__(self, message="Unable to connect to the MediCart database"):
        self.message = message
        super().__init__(self.message)
