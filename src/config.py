"""
Application configuration management using Pydantic BaseSettings.
"""
import os
from typing import List, Literal, Optional
from pydantic import Field, field_validator, AnyUrl
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support and validation."""
    
    # Application settings
    APP_NAME: str = "Professional FastAPI Project"
    DEBUG: bool = False
    ENVIRONMENT: Literal["development", "testing", "staging", "production"] = Field(
        default="development",
        description="Application environment"
    )
    HOST: str = Field(default="0.0.0.0", description="Application host")
    PORT: int = Field(default=8000, ge=1, le=65535, description="Application port")
    
    # Database settings
    DATABASE_URL: str = Field(
        description="Database connection URL"
    )
    DATABASE_POOL_SIZE: int = Field(default=10, ge=1, le=50)
    DATABASE_MAX_OVERFLOW: int = Field(default=20, ge=0, le=100)
    DATABASE_POOL_TIMEOUT: int = Field(default=30, ge=1, le=300)
    DATABASE_POOL_RECYCLE: int = Field(default=3600, ge=300, le=86400)

    # Redis settings
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )
    
    # Security settings
    SECRET_KEY: str = Field(
        description="Secret key for JWT token signing"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=30)
    
    # CORS settings
    ALLOWED_HOSTS: List[str] = Field(default=["*"])
    ALLOWED_ORIGINS: List[str] = Field(default=["*"])
    ALLOWED_METHODS: List[str] = Field(default=["*"])
    ALLOWED_HEADERS: List[str] = Field(default=["*"])
    ALLOW_CREDENTIALS: bool = True
    
    # API settings
    API_V1_PREFIX: str = "/api/v1"
    DOCS_URL: str = "/docs"
    REDOC_URL: str = "/redoc"
    OPENAPI_URL: str = "/openapi.json"
    
    # Logging settings
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Performance settings
    SLOW_REQUEST_THRESHOLD: float = Field(default=1.0, ge=0.1, le=10.0)
    REQUEST_TIMEOUT: int = Field(default=30, ge=1, le=300)
    
    # Email settings
    SMTP_HOST: str = Field(default="", description="SMTP server host")
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USERNAME: str = Field(default="")
    SMTP_PASSWORD: str = Field(default="")
    SMTP_USE_TLS: bool = True
    EMAIL_FROM: str = Field(default="noreply@example.com")
    
    # File upload settings
    MAX_FILE_SIZE: int = Field(default=10485760, ge=1024, le=104857600)  # 10MB default, max 100MB
    ALLOWED_FILE_TYPES: List[str] = Field(default=["image/jpeg", "image/png", "image/gif"])
    
    # Rate limiting settings
    RATE_LIMIT_REQUESTS: int = Field(default=100, ge=1, le=10000)
    RATE_LIMIT_WINDOW: int = Field(default=3600, ge=60, le=86400)  # 1 hour default
    
    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v):
        """Validate database URL format."""
        if not v:
            raise ValueError("DATABASE_URL is required")
        
        # Check if it's a valid PostgreSQL or SQLite URL
        if not (v.startswith("postgresql://") or v.startswith("postgresql+asyncpg://") or v.startswith("sqlite+aiosqlite://")):
            raise ValueError("DATABASE_URL must be a valid PostgreSQL or SQLite URL")
        
        return v
    
    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v, info):
        """Validate secret key strength."""
        if not v:
            raise ValueError("SECRET_KEY is required")
        
        environment = info.data.get("ENVIRONMENT", "development") if info.data else "development"
        
        # In production, require a strong secret key
        if environment == "production":
            if len(v) < 32:
                raise ValueError("SECRET_KEY must be at least 32 characters in production")
            if v == "your-secret-key-change-in-production":
                raise ValueError("Default SECRET_KEY cannot be used in production")
        
        return v
    
    @field_validator("ALLOWED_HOSTS")
    @classmethod
    def validate_allowed_hosts(cls, v, info):
        """Validate CORS allowed hosts for production."""
        environment = info.data.get("ENVIRONMENT", "development") if info.data else "development"
        
        # In production, wildcard should not be used
        if environment == "production" and "*" in v:
            raise ValueError("Wildcard '*' should not be used for ALLOWED_HOSTS in production")
        
        return v
    
    @field_validator("DEBUG")
    @classmethod
    def validate_debug_setting(cls, v, info):
        """Ensure DEBUG is False in production."""
        environment = info.data.get("ENVIRONMENT", "development") if info.data else "development"
        
        if environment == "production" and v:
            raise ValueError("DEBUG must be False in production environment")
        
        return v
    
    def get_database_url(self) -> str:
        """Get the database URL with proper async driver."""
        if self.DATABASE_URL.startswith("postgresql://"):
            return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
        return self.DATABASE_URL
    
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.ENVIRONMENT == "development"
    
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT == "production"
    
    def is_testing(self) -> bool:
        """Check if running in testing environment."""
        return self.ENVIRONMENT == "testing"
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "validate_assignment": True,
        "extra": "ignore"
    }


def get_settings() -> Settings:
    """Get application settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()