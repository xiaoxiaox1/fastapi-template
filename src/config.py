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
        default="development", description="Application environment"
    )
    HOST: str = Field(default="0.0.0.0", description="Application host")
    PORT: int = Field(default=8000, ge=1, le=65535, description="Application port")

    # Database settings
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://user:password@localhost/fastapi_db",
        description="Database connection URL",
    )

    # Security settings
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT token signing",
    )

    # Rate limiting settings
    RATE_LIMIT_REQUESTS: int = Field(default=100, ge=1, le=10000)
    RATE_LIMIT_WINDOW: int = Field(default=3600, ge=60, le=86400)  # 1 hour default

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v):
        """Validate database URL format."""
        if not v:
            raise ValueError("DATABASE_URL is required")

        # Check if it's a valid PostgreSQL URL
        if not (v.startswith("postgresql://") or v.startswith("postgresql+asyncpg://")):
            raise ValueError("DATABASE_URL must be a valid PostgreSQL URL")

        return v

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v, info):
        """Validate secret key strength."""
        if not v:
            raise ValueError("SECRET_KEY is required")

        environment = (
            info.data.get("ENVIRONMENT", "development") if info.data else "development"
        )

        # In production, require a strong secret key
        if environment == "production":
            if len(v) < 32:
                raise ValueError(
                    "SECRET_KEY must be at least 32 characters in production"
                )
            if v == "your-secret-key-change-in-production":
                raise ValueError("Default SECRET_KEY cannot be used in production")

        return v

    @field_validator("ALLOWED_HOSTS")
    @classmethod
    def validate_allowed_hosts(cls, v, info):
        """Validate CORS allowed hosts for production."""
        environment = (
            info.data.get("ENVIRONMENT", "development") if info.data else "development"
        )

        # In production, wildcard should not be used
        if environment == "production" and "*" in v:
            raise ValueError(
                "Wildcard '*' should not be used for ALLOWED_HOSTS in production"
            )

        return v

    @field_validator("DEBUG")
    @classmethod
    def validate_debug_setting(cls, v, info):
        """Ensure DEBUG is False in production."""
        environment = (
            info.data.get("ENVIRONMENT", "development") if info.data else "development"
        )

        if environment == "production" and v:
            raise ValueError("DEBUG must be False in production environment")

        return v

    def get_database_url(self) -> str:
        """Get the database URL with proper async driver."""
        if self.DATABASE_URL.startswith("postgresql://"):
            return self.DATABASE_URL.replace(
                "postgresql://", "postgresql+asyncpg://", 1
            )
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
    "env_file": [
        "config/.env.base",
        "config/environments/.env.development",
        ".env.local",  # Allow local overrides
    ],
    "env_file_encoding": "utf-8",
    "case_sensitive": True,
    "validate_assignment": True,
    "extra": "ignore",
}


def get_settings() -> Settings:
    """Get application settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
