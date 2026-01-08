"""
Global exception classes and handlers.
"""
from datetime import datetime
from fastapi import Request
from fastapi.responses import JSONResponse


class APIException(Exception):
    """Base API exception class."""
    
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(APIException):
    """Data validation errors."""
    
    def __init__(self, message: str):
        super().__init__(message, 422)


class NotFoundError(APIException):
    """Resource not found errors."""
    
    def __init__(self, resource: str):
        super().__init__(f"{resource} not found", 404)


class AuthenticationError(APIException):
    """Authentication errors."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, 401)


class AuthorizationError(APIException):
    """Authorization errors."""
    
    def __init__(self, message: str = "Access denied"):
        super().__init__(message, 403)


class DatabaseError(APIException):
    """Database operation errors."""
    
    def __init__(self, message: str = "Database operation failed"):
        super().__init__(message, 500)


class DatabaseConnectionError(DatabaseError):
    """Database connection errors."""
    
    def __init__(self, message: str = "Database connection failed"):
        super().__init__(message)


class DatabaseConstraintError(DatabaseError):
    """Database constraint violation errors."""
    
    def __init__(self, message: str = "Database constraint violation"):
        super().__init__(message, 409)


class ConflictError(APIException):
    """Resource conflict errors."""
    
    def __init__(self, message: str = "Resource conflict"):
        super().__init__(message, 409)


class InternalServerError(APIException):
    """Internal server errors."""
    
    def __init__(self, message: str = "Internal server error"):
        super().__init__(message, 500)


async def api_exception_handler(request: Request, exc: APIException):
    """Global exception handler for API exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "message": exc.message,
                "type": exc.__class__.__name__,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )


async def database_exception_handler(request: Request, exc: Exception):
    """Handle database-related exceptions."""
    import logging
    from sqlalchemy.exc import IntegrityError, OperationalError, DisconnectionError
    
    logger = logging.getLogger(__name__)
    logger.error(f"Database error: {str(exc)}")
    
    if isinstance(exc, IntegrityError):
        return JSONResponse(
            status_code=409,
            content={
                "error": {
                    "message": "Database constraint violation",
                    "type": "DatabaseConstraintError",
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        )
    elif isinstance(exc, (OperationalError, DisconnectionError)):
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "message": "Database connection error",
                    "type": "DatabaseConnectionError",
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        )
    else:
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "message": "Database operation failed",
                    "type": "DatabaseError",
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        )


async def validation_exception_handler(request: Request, exc: Exception):
    """Handle Pydantic validation exceptions."""
    from pydantic import ValidationError as PydanticValidationError
    import logging
    
    logger = logging.getLogger(__name__)
    logger.warning(f"Validation error: {str(exc)}")
    
    if isinstance(exc, PydanticValidationError):
        errors = []
        for error in exc.errors():
            errors.append({
                "field": ".".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "type": error["type"]
            })
        
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "message": "Validation failed",
                    "type": "ValidationError",
                    "details": errors,
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        )
    
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "message": "Validation error",
                "type": "ValidationError",
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle all other unhandled exceptions."""
    import logging
    
    logger = logging.getLogger(__name__)
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "message": "Internal server error",
                "type": "InternalServerError",
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )