"""
Post-specific exception classes.
"""
from src.exceptions import APIException


class PostNotFoundError(APIException):
    """Exception raised when a post is not found."""
    
    def __init__(self, post_identifier: str = "Post"):
        super().__init__(f"{post_identifier} not found", 404)


class PostSlugConflictError(APIException):
    """Exception raised when a post slug conflicts with existing slug."""
    
    def __init__(self, message: str = "Post slug already exists"):
        super().__init__(message, 409)


class PostAccessDeniedError(APIException):
    """Exception raised when user doesn't have access to a post."""
    
    def __init__(self, message: str = "Access denied to post"):
        super().__init__(message, 403)


class PostValidationError(APIException):
    """Exception raised when post data validation fails."""
    
    def __init__(self, message: str = "Post validation failed"):
        super().__init__(message, 422)


class PostOwnershipError(APIException):
    """Exception raised when user is not the owner of a post."""
    
    def __init__(self, message: str = "You are not the owner of this post"):
        super().__init__(message, 403)