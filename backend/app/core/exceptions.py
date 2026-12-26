# backend/app/core/exceptions.py
class DomainError(Exception):
    """Base exception for application business rule errors."""

    def __init__(self, message: str, *, code: str = "domain_error") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class NotFoundError(DomainError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, code="not_found")


class ForbiddenError(DomainError):
    def __init__(self, message: str = "Access denied") -> None:
        super().__init__(message, code="forbidden")


class ConflictError(DomainError):
    def __init__(self, message: str = "Operation conflicts with current state") -> None:
        super().__init__(message, code="conflict")


class ValidationRuleError(DomainError):
    def __init__(self, message: str = "Business rule validation failed") -> None:
        super().__init__(message, code="invalid_request")
