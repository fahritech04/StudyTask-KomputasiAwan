class ApiError(Exception):
    def __init__(self, status, message, fields=None, code=None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.fields = fields
        self.code = code
