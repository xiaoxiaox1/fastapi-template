"""
User Pydantic schemas for request/response validation.
"""

from typing import Optional
from uuid import UUID

from pydantic import EmailStr, Field, field_validator

from ..schemas import BaseSchema, TimestampMixin, IDMixin


class UserBase(BaseSchema):
    """Base user schema with common fields."""

    email: EmailStr = Field(
        ..., description="User's email address", examples=["user@example.com"]
    )
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Unique username (alphanumeric, underscore, hyphen only)",
        examples=["john_doe", "user123"],
    )
    first_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="User's first name",
        examples=["John"],
    )
    last_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="User's last name",
        examples=["Doe"],
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username format and restrictions."""
        if not v:
            raise ValueError("Username cannot be empty")

        # Check for reserved usernames
        reserved_usernames = {
            "admin",
            "administrator",
            "root",
            "api",
            "www",
            "mail",
            "ftp",
            "support",
            "help",
            "info",
            "contact",
            "about",
            "terms",
            "privacy",
        }
        if v.lower() in reserved_usernames:
            raise ValueError(f'Username "{v}" is reserved')

        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name_fields(cls, v: str) -> str:
        """Validate name fields contain only letters, spaces, hyphens, and apostrophes."""
        if not v.replace(" ", "").replace("-", "").replace("'", "").isalpha():
            raise ValueError(
                "Name can only contain letters, spaces, hyphens, and apostrophes"
            )
        return v.title()  # Capitalize properly


class UserCreate(UserBase):
    """Schema for user registration."""

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="User's password (minimum 8 characters)",
        examples=["SecurePassword123!"],
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")

        # Check for at least one uppercase letter
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")

        # Check for at least one lowercase letter
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")

        # Check for at least one digit
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")

        return v


class UserUpdate(BaseSchema):
    """Schema for user profile updates."""

    email: Optional[EmailStr] = Field(
        None, description="Updated email address", examples=["newemail@example.com"]
    )
    username: Optional[str] = Field(
        None,
        min_length=3,
        max_length=50,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Updated username",
        examples=["new_username"],
    )
    first_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Updated first name",
        examples=["Jane"],
    )
    last_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Updated last name",
        examples=["Smith"],
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        """Validate username format and restrictions."""
        if v is None:
            return v

        if not v:
            raise ValueError("Username cannot be empty")

        # Check for reserved usernames
        reserved_usernames = {
            "admin",
            "administrator",
            "root",
            "api",
            "www",
            "mail",
            "ftp",
            "support",
            "help",
            "info",
            "contact",
            "about",
            "terms",
            "privacy",
        }
        if v.lower() in reserved_usernames:
            raise ValueError(f'Username "{v}" is reserved')

        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name_fields(cls, v: Optional[str]) -> Optional[str]:
        """Validate name fields contain only letters, spaces, hyphens, and apostrophes."""
        if v is None:
            return v

        if not v.replace(" ", "").replace("-", "").replace("'", "").isalpha():
            raise ValueError(
                "Name can only contain letters, spaces, hyphens, and apostrophes"
            )
        return v.title()  # Capitalize properly


class UserResponse(UserBase, IDMixin, TimestampMixin):
    """Schema for user responses."""

    is_active: bool = Field(
        ..., description="Whether the user account is active", examples=[True]
    )
    is_creator: bool = Field(
        ..., description="Whether the user has creator privileges", examples=[False]
    )


class UserPublic(BaseSchema):
    """Public user schema with limited information."""

    id: UUID
    username: str
    first_name: str
    last_name: str
    is_creator: bool


class PasswordUpdate(BaseSchema):
    """Schema for password updates."""

    current_password: str = Field(
        ...,
        description="Current password for verification",
        examples=["CurrentPassword123!"],
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password",
        examples=["NewSecurePassword123!"],
    )

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        """Validate new password strength."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")

        # Check for at least one uppercase letter
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")

        # Check for at least one lowercase letter
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")

        # Check for at least one digit
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")

        return v
