"""
FastAPI application initialization and configuration.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from pydantic import ValidationError

from src.config import settings
from src.database import engine
from src.auth.router import router as auth_router
from src.users.router import router as users_router
from src.posts.router import router as posts_router
from src.exceptions import (
    APIException,
    api_exception_handler,
    database_exception_handler,
    validation_exception_handler,
    general_exception_handler
)
from src.middleware import LoggingMiddleware, SecurityHeadersMiddleware, PerformanceMonitoringMiddleware


# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} in {settings.ENVIRONMENT} environment")
    logger.info(f"Debug mode: {settings.DEBUG}")
    
    # Validate configuration
    try:
        # Test database connection
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        logger.info("Database connection successful")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    await engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    
    # Determine if docs should be enabled
    docs_url = settings.DOCS_URL if not settings.is_production() else None
    redoc_url = settings.REDOC_URL if not settings.is_production() else None
    openapi_url = settings.OPENAPI_URL if not settings.is_production() else None
    
    app = FastAPI(
        title=settings.APP_NAME,
        description="""
        ## Professional FastAPI Application

        A comprehensive FastAPI application demonstrating industry best practices including:

        * **User Management**: Complete user registration, authentication, and profile management
        * **Content Management**: Create, update, and manage blog posts with rich content
        * **JWT Authentication**: Secure token-based authentication with refresh tokens
        * **Role-Based Access**: Creator privileges and user role management
        * **Async Operations**: Full async/await support for optimal performance
        * **Data Validation**: Comprehensive Pydantic validation with detailed error messages
        * **API Documentation**: Auto-generated OpenAPI documentation with examples

        ### Authentication

        Most endpoints require authentication using JWT tokens. To authenticate:

        1. Register a new account at `/api/v1/users/register`
        2. Login at `/api/v1/auth/login` to get access and refresh tokens
        3. Include the access token in the `Authorization` header: `Bearer <token>`
        4. Use the refresh token at `/api/v1/auth/refresh` to get new access tokens

        ### Error Handling

        The API returns consistent error responses with appropriate HTTP status codes:

        * `400` - Bad Request (validation errors, business logic violations)
        * `401` - Unauthorized (authentication required or failed)
        * `403` - Forbidden (insufficient permissions)
        * `404` - Not Found (resource doesn't exist)
        * `409` - Conflict (duplicate resources, constraint violations)
        * `422` - Unprocessable Entity (request validation failed)
        * `500` - Internal Server Error (unexpected server errors)

        ### Rate Limiting

        API endpoints are rate-limited to ensure fair usage and system stability.
        """,
        version="1.0.0",
        debug=settings.DEBUG,
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
        contact={
            "name": "API Support",
            "email": "support@example.com",
        },
        license_info={
            "name": "MIT License",
            "url": "https://opensource.org/licenses/MIT",
        },
        servers=[
            {
                "url": f"http://localhost:{settings.PORT}",
                "description": "Development server"
            },
            {
                "url": "https://api.example.com",
                "description": "Production server"
            }
        ]
    )

    # Add custom middleware (order matters - last added is executed first)
    app.add_middleware(
        PerformanceMonitoringMiddleware, 
        slow_request_threshold=settings.SLOW_REQUEST_THRESHOLD
    )
    app.add_middleware(SecurityHeadersMiddleware, environment=settings.ENVIRONMENT)
    app.add_middleware(LoggingMiddleware)

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=settings.ALLOW_CREDENTIALS,
        allow_methods=settings.ALLOWED_METHODS,
        allow_headers=settings.ALLOWED_HEADERS,
    )

    # Register exception handlers
    app.add_exception_handler(APIException, api_exception_handler)
    app.add_exception_handler(SQLAlchemyError, database_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)

    # Include routers with API prefix
    app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
    app.include_router(users_router, prefix=settings.API_V1_PREFIX)
    app.include_router(posts_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()


@app.get(
    "/health",
    tags=["System"],
    summary="Health Check",
    description="Check the health status of the API and its dependencies",
    responses={
        200: {
            "description": "Service is healthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "environment": "development",
                        "version": "1.0.0",
                        "timestamp": "2024-01-15T10:30:00Z",
                        "database": "connected"
                    }
                }
            }
        },
        503: {
            "description": "Service is unhealthy",
            "content": {
                "application/json": {
                    "example": {
                        "status": "unhealthy",
                        "environment": "development",
                        "version": "1.0.0",
                        "timestamp": "2024-01-15T10:30:00Z",
                        "database": "disconnected",
                        "errors": ["Database connection failed"]
                    }
                }
            }
        }
    }
)
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    
    Returns the current status of the API and its dependencies.
    This endpoint does not require authentication.
    """
    from datetime import datetime
    
    try:
        # Test database connection
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        database_status = "connected"
        status = "healthy"
        status_code = 200
    except Exception as e:
        database_status = "disconnected"
        status = "unhealthy"
        status_code = 503
    
    response_data = {
        "status": status,
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "database": database_status
    }
    
    if status == "unhealthy":
        response_data["errors"] = [f"Database connection failed"]
    
    return response_data


@app.get(
    "/health/detailed",
    tags=["System"],
    summary="Detailed Health Check",
    description="Get detailed health information about all system components",
    responses={
        200: {
            "description": "Detailed system health information",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "environment": "development",
                        "version": "1.0.0",
                        "timestamp": "2024-01-15T10:30:00Z",
                        "uptime_seconds": 3600,
                        "components": {
                            "database": {
                                "status": "healthy",
                                "response_time_ms": 15,
                                "pool_size": 10,
                                "active_connections": 2
                            },
                            "memory": {
                                "status": "healthy",
                                "usage_mb": 128,
                                "available_mb": 1024
                            }
                        }
                    }
                }
            }
        }
    }
)
async def detailed_health_check():
    """
    Detailed health check endpoint with comprehensive system information.
    
    Returns detailed information about system components and their health status.
    This endpoint does not require authentication.
    """
    import psutil
    from datetime import datetime
    import time
    
    start_time = time.time()
    components = {}
    overall_status = "healthy"
    errors = []
    
    # Database health check
    try:
        db_start = time.time()
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        db_response_time = (time.time() - db_start) * 1000
        
        components["database"] = {
            "status": "healthy",
            "response_time_ms": round(db_response_time, 2),
            "pool_size": settings.DATABASE_POOL_SIZE,
            "active_connections": engine.pool.checkedout()
        }
    except Exception as e:
        components["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_status = "unhealthy"
        errors.append("Database connection failed")
    
    # Memory health check
    try:
        memory = psutil.virtual_memory()
        process = psutil.Process()
        process_memory = process.memory_info()
        
        components["memory"] = {
            "status": "healthy",
            "usage_mb": round(process_memory.rss / 1024 / 1024, 2),
            "available_mb": round(memory.available / 1024 / 1024, 2),
            "usage_percent": memory.percent
        }
    except Exception as e:
        components["memory"] = {
            "status": "unknown",
            "error": str(e)
        }
    
    # CPU health check
    try:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        components["cpu"] = {
            "status": "healthy" if cpu_percent < 80 else "warning",
            "usage_percent": cpu_percent,
            "cores": psutil.cpu_count()
        }
    except Exception as e:
        components["cpu"] = {
            "status": "unknown",
            "error": str(e)
        }
    
    response_data = {
        "status": overall_status,
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "uptime_seconds": round(time.time() - start_time, 2),
        "components": components
    }
    
    if errors:
        response_data["errors"] = errors
    
    return response_data


@app.get(
    "/health/ready",
    tags=["System"],
    summary="Readiness Check",
    description="Check if the application is ready to serve requests",
    responses={
        200: {
            "description": "Application is ready",
            "content": {
                "application/json": {
                    "example": {
                        "ready": True,
                        "timestamp": "2024-01-15T10:30:00Z"
                    }
                }
            }
        },
        503: {
            "description": "Application is not ready",
            "content": {
                "application/json": {
                    "example": {
                        "ready": False,
                        "timestamp": "2024-01-15T10:30:00Z",
                        "reason": "Database not available"
                    }
                }
            }
        }
    }
)
async def readiness_check():
    """
    Readiness check endpoint for Kubernetes and container orchestration.
    
    Returns whether the application is ready to serve requests.
    This endpoint does not require authentication.
    """
    from datetime import datetime
    
    try:
        # Test database connection
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        
        return {
            "ready": True,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except Exception as e:
        return {
            "ready": False,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "reason": "Database not available"
        }


@app.get(
    "/health/live",
    tags=["System"],
    summary="Liveness Check",
    description="Check if the application is alive and responding",
    responses={
        200: {
            "description": "Application is alive",
            "content": {
                "application/json": {
                    "example": {
                        "alive": True,
                        "timestamp": "2024-01-15T10:30:00Z"
                    }
                }
            }
        }
    }
)
async def liveness_check():
    """
    Liveness check endpoint for Kubernetes and container orchestration.
    
    Returns whether the application is alive and responding.
    This endpoint does not require authentication and should always return 200.
    """
    from datetime import datetime
    
    return {
        "alive": True,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@app.get(
    "/",
    tags=["System"],
    summary="API Information",
    description="Get basic information about the API and available endpoints",
    responses={
        200: {
            "description": "API information",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Welcome to Professional FastAPI Application",
                        "environment": "development",
                        "version": "1.0.0",
                        "docs_url": "/docs",
                        "redoc_url": "/redoc",
                        "health_check": "/health",
                        "api_prefix": "/api/v1"
                    }
                }
            }
        }
    }
)
async def root():
    """
    Root endpoint providing basic API information.
    
    Returns information about the API including documentation URLs
    and available endpoints. This endpoint does not require authentication.
    """
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
        "docs_url": "/docs" if not settings.is_production() else None,
        "redoc_url": "/redoc" if not settings.is_production() else None,
        "health_check": "/health",
        "api_prefix": settings.API_V1_PREFIX
    }


if __name__ == "__main__":
    import uvicorn
    
    # Configure uvicorn logging
    log_config = uvicorn.config.LOGGING_CONFIG
    log_config["formatters"]["default"]["fmt"] = settings.LOG_FORMAT
    log_config["formatters"]["access"]["fmt"] = settings.LOG_FORMAT
    
    uvicorn.run(
        "src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.is_development(),
        log_level=settings.LOG_LEVEL.lower(),
        log_config=log_config
    )