"""Custom exceptions for ChatbotForEveryone."""
from fastapi import HTTPException, status


class CFEException(HTTPException):
    """Base exception."""
    def __init__(self, detail: str, status_code: int = 400):
        super().__init__(status_code=status_code, detail=detail)


class UnauthorizedException(CFEException):
    def __init__(self, detail: str = "Not authenticated"):
        super().__init__(status_code=401, detail=detail)


class ForbiddenException(CFEException):
    def __init__(self, detail: str = "Access denied"):
        super().__init__(status_code=403, detail=detail)


class NotFoundException(CFEException):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(status_code=404, detail=detail)


class RateLimitException(CFEException):
    def __init__(self, detail: str = "Rate limit exceeded"):
        super().__init__(status_code=429, detail=detail)


class QuotaExceededException(CFEException):
    def __init__(self, detail: str = "Monthly message quota exceeded"):
        super().__init__(status_code=402, detail=detail)