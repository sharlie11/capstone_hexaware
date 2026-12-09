class OrderException(Exception):
    def __init__(self, message="Order processing error"):
        self.message = message
        super().__init__(self.message)
