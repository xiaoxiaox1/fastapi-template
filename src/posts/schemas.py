"""
Post Pydantic schemas for request/response validation.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import Field, field_validator

from src.schemas import BaseSchema, TimestampMixin, IDMixin
from src.users.schemas import UserPublic


class PostBase(BaseSchema):
    """Base post schema with common fields."""
    
    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Post title",
        examples=["My First Blog Post", "Introduction to FastAPI"]
    )
    content: str = Field(
        ...,
        min_length=1,
        description="Post content in markdown format",
        examples=["This is the content of my blog post..."]
    )
    is_published: bool = Field(
        default=False,
        description="Whether the post is published",
        examples=[True, False]
    )
    
    @field_validator('title')
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate post title."""
        if not v or not v.strip():
            raise ValueError('Title cannot be empty or only whitespace')
        
        # Remove excessive whitespace
        title = ' '.join(v.split())
        
        # Check for minimum meaningful content
        if len(title.replace(' ', '')) < 3:
            raise ValueError('Title must contain at least 3 non-space characters')
        
        return title
    
    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Validate post content."""
        if not v or not v.strip():
            raise ValueError('Content cannot be empty or only whitespace')
        
        # Check minimum content length (meaningful content)
        content_without_whitespace = ''.join(v.split())
        if len(content_without_whitespace) < 10:
            raise ValueError('Content must contain at least 10 non-whitespace characters')
        
        # Check maximum content length (reasonable limit)
        if len(v) > 100000:  # 100KB limit
            raise ValueError('Content is too long (maximum 100,000 characters)')
        
        return v.strip()


class PostCreate(PostBase):
    """Schema for post creation."""
    
    # Inherit all fields from PostBase
    # Additional validation can be added here if needed
    pass


class PostUpdate(BaseSchema):
    """Schema for post updates."""
    
    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=200,
        description="Updated post title",
        examples=["Updated Blog Post Title"]
    )
    content: Optional[str] = Field(
        None,
        min_length=1,
        description="Updated post content",
        examples=["This is the updated content..."]
    )
    is_published: Optional[bool] = Field(
        None,
        description="Updated publication status",
        examples=[True, False]
    )
    
    @field_validator('title')
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        """Validate post title."""
        if v is None:
            return v
        
        if not v or not v.strip():
            raise ValueError('Title cannot be empty or only whitespace')
        
        # Remove excessive whitespace
        title = ' '.join(v.split())
        
        # Check for minimum meaningful content
        if len(title.replace(' ', '')) < 3:
            raise ValueError('Title must contain at least 3 non-space characters')
        
        return title
    
    @field_validator('content')
    @classmethod
    def validate_content(cls, v: Optional[str]) -> Optional[str]:
        """Validate post content."""
        if v is None:
            return v
        
        if not v or not v.strip():
            raise ValueError('Content cannot be empty or only whitespace')
        
        # Check minimum content length (meaningful content)
        content_without_whitespace = ''.join(v.split())
        if len(content_without_whitespace) < 10:
            raise ValueError('Content must contain at least 10 non-whitespace characters')
        
        # Check maximum content length (reasonable limit)
        if len(v) > 100000:  # 100KB limit
            raise ValueError('Content is too long (maximum 100,000 characters)')
        
        return v.strip()


class PostResponse(PostBase, IDMixin, TimestampMixin):
    """Schema for post responses."""
    
    slug: str = Field(
        ...,
        description="URL-friendly slug generated from title",
        examples=["my-first-blog-post", "introduction-to-fastapi"]
    )
    creator: UserPublic = Field(
        ...,
        description="Post creator information"
    )
    published_at: Optional[datetime] = Field(
        None,
        description="When the post was published",
        examples=["2024-01-15T10:30:00Z"]
    )


class PostSummary(BaseSchema):
    """Schema for post summaries in lists."""
    
    id: UUID
    title: str
    slug: str
    is_published: bool
    published_at: Optional[datetime]
    created_at: datetime
    creator: UserPublic
    
    # Add a preview of content (first 200 characters)
    content_preview: str = Field(
        ...,
        description="First 200 characters of post content",
        examples=["This is the beginning of the post content..."]
    )


class PostListResponse(BaseSchema):
    """Schema for paginated post list responses."""
    
    posts: list[PostSummary] = Field(
        ...,
        description="List of posts"
    )
    total: int = Field(
        ...,
        description="Total number of posts",
        examples=[42]
    )
    page: int = Field(
        ...,
        description="Current page number",
        examples=[1]
    )
    per_page: int = Field(
        ...,
        description="Number of posts per page",
        examples=[10]
    )
    total_pages: int = Field(
        ...,
        description="Total number of pages",
        examples=[5]
    )


class PostFilters(BaseSchema):
    """Schema for post filtering parameters."""
    
    published_only: bool = Field(
        default=True,
        description="Show only published posts",
        examples=[True, False]
    )
    creator_id: Optional[UUID] = Field(
        None,
        description="Filter by creator ID",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    search: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Search in title and content",
        examples=["FastAPI", "tutorial"]
    )
    
    @field_validator('search')
    @classmethod
    def validate_search(cls, v: Optional[str]) -> Optional[str]:
        """Validate search query."""
        if v is None:
            return v
        
        # Remove excessive whitespace
        search_query = ' '.join(v.split())
        
        if not search_query:
            return None
        
        return search_query