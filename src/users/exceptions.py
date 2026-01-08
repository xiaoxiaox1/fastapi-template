"""
User-specific exception classes.
"""
from uuid import UUID
from src.exceptions import APIException, NotFoundError, ValidationError


class UserNotFoundError(NotFoundError):
    """Exception raised when a user is not found."""
    
    def __init__(self, user_id: UUID):
        super().__init__(f"User with ID {user_id}")


class EmailAlreadyExistsError(ValidationError):
    """Exception raised when trying to use an email that already exists."""
    
    def __init__(self, email: str):
        super().__init__(f"Email '{email}' is already registered")


class UsernameAlreadyExistsError(ValidationError):
    """Exception raised when trying to use a username that already exists."""
    
    def __init__(self, username: str):
        super().__init__(f"Username '{username}' is already taken")


class InvalidPasswordError(ValidationError):
    """Exception raised when the current password is incorrect."""
    
    def __init__(self):
        super().__init__("Current password is incorrect")


class UserInactiveError(APIException):
    """Exception raised when trying to perform operations on inactive user."""
    
    def __init__(self, user_id: UUID):
        super().__init__(f"User {user_id} is inactive", 403)