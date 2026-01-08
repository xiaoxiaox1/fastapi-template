"""
Authentication Pydantic schemas for request/response validation.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import EmailStr, Field

from src.schemas import BaseSchema, TimestampMixin, IDMixin


class LoginRequest(BaseSchema):
    """Schema for user login requests."""
    
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["user@example.com"]
    )
    password: str = Field(
        ...,
        description="User's password",
        examples=["SecurePassword123!"]
    )


class TokenResponse(BaseSchema):
    """Schema for authentication token responses."""
    
    access_token: str = Field(
        ...,
        description="JWT access token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )
    refresh_token: str = Field(
        ...,
        description="JWT refresh token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )
    token_type: str = Field(
        default="bearer",
        description="Token type",
        examples=["bearer"]
    )
    expires_in: int = Field(
        ...,
        description="Access token expiration time in seconds",
        examples=[1800]
    )


class RefreshTokenRequest(BaseSchema):
    """Schema for token refresh requests."""
    
    refresh_token: str = Field(
        ...,
        description="Valid refresh token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )


class RefreshTokenResponse(BaseSchema):
    """Schema for refresh token database model responses."""
    
    id: UUID
    token: str
    expires_at: datetime
    user_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None


class LogoutRequest(BaseSchema):
    """Schema for logout requests."""
    
    refresh_token: Optional[str] = Field(
        None,
        description="Refresh token to invalidate",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )


class PasswordResetRequest(BaseSchema):
    """Schema for password reset requests."""
    
    email: EmailStr = Field(
        ...,
        description="Email address for password reset",
        examples=["user@example.com"]
    )


class PasswordResetConfirm(BaseSchema):
    """Schema for password reset confirmation."""
    
    token: str = Field(
        ...,
        description="Password reset token",
        examples=["abc123def456"]
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password",
        examples=["NewSecurePassword123!"]
    )