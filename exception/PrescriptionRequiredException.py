class PrescriptionRequiredException(Exception):
    def __init__(self, message="A valid prescription is required for one or more medicines"):
        self.message = message
        super().__init__(self.message)
