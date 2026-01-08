"""
Post database models.
"""
import re
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Index, event
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID

from src.database import BaseModel


class Post(BaseModel):
    """Post model for content management."""
    __tablename__ = "posts"
    
    # Content fields
    title = Column(String(200), nullable=False)
    slug = Column(String(250), unique=True, nullable=False, index=True)
    content = Column(Text, nullable=False)
    
    # Publishing fields
    is_published = Column(Boolean, default=False, nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    creator_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("users.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    creator = relationship("User", back_populates="posts", lazy="selectin")
    
    # Indexes for performance
    __table_args__ = (
        Index("idx_post_creator_published", "creator_id", "is_published"),
        Index("idx_post_published_date", "published_at", "is_published"),
        Index("idx_post_slug_active", "slug"),
    )
    
    def __repr__(self) -> str:
        return f"<Post(id={self.id}, title={self.title}, slug={self.slug})>"
    
    @staticmethod
    def generate_slug(title: str) -> str:
        """Generate a URL-friendly slug from the title."""
        # Convert to lowercase and replace spaces with hyphens
        slug = title.lower().strip()
        # Remove special characters except hyphens and alphanumeric
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        # Replace multiple spaces/hyphens with single hyphen
        slug = re.sub(r'[\s-]+', '-', slug)
        # Remove leading/trailing hyphens
        slug = slug.strip('-')
        # Limit length
        return slug[:200] if slug else "untitled"


# Event listener to auto-generate slug before insert/update
@event.listens_for(Post, 'before_insert')
@event.listens_for(Post, 'before_update')
def generate_slug_on_save(mapper, connection, target):
    """Automatically generate slug from title before saving."""
    if target.title and (not target.slug or target.slug == ""):
        target.slug = Post.generate_slug(target.title)