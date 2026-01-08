"""
Authentication-specific exception classes.
"""
from src.exceptions import APIException, AuthenticationError as BaseAuthenticationError


class AuthenticationError(BaseAuthenticationError):
    """Raised when authentication fails."""
    pass


class AuthorizationError(APIException):
    """Raised when user lacks permission for an action."""
    
    def __init__(self, message: str = "Access denied"):
        super().__init__(message, status_code=403)


class TokenExpiredError(AuthenticationError):
    """Raised when a token has expired."""
    
    def __init__(self, message: str = "Token has expired"):
        super().__init__(message)


class InvalidTokenError(AuthenticationError):
    """Raised when a token is invalid or malformed."""
    
    def __init__(self, message: str = "Invalid token"):
        super().__init__(message)