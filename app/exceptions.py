class NotFoundException(Exception):
    def __init__(self, detail: str = "Resource not found"):
        self.detail = detail
        super().__init__(detail)


class InsufficientStockException(Exception):
    def __init__(self, detail: str = "Insufficient stock"):
        self.detail = detail
        super().__init__(detail)


class DuplicateEmailException(Exception):
    def __init__(self, detail: str = "Email already in use"):
        self.detail = detail
        super().__init__(detail)


class InvalidStatusTransitionException(Exception):
    def __init__(self, detail: str = "Invalid status transition"):
        self.detail = detail
        super().__init__(detail)
