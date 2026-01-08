"""
Base Pydantic schemas with common configuration and mixins.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    """Base schema with common configuration for all Pydantic models."""
    
    model_config = ConfigDict(
        # Enable ORM mode for SQLAlchemy model conversion
        from_attributes=True,
        # Validate assignments after model creation
        validate_assignment=True,
        # Allow arbitrary types (useful for UUID, datetime, etc.)
        arbitrary_types_allowed=True,
        # Strip whitespace from string fields
        str_strip_whitespace=True,
        # Use enum values instead of enum objects in serialization
        use_enum_values=True,
        # Validate default values
        validate_default=True,
        # Extra fields are forbidden by default
        extra="forbid"
    )


class TimestampMixin(BaseModel):
    """Mixin for models that include timestamp fields."""
    
    created_at: datetime
    updated_at: Optional[datetime] = None


class IDMixin(BaseModel):
    """Mixin for models that include ID field."""
    
    id: UUID