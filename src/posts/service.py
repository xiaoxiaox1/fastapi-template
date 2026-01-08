"""
Post management business logic and services.
"""
from datetime import datetime
from typing import Optional, List, Tuple
from uuid import UUID

from sqlalchemy import select, func, or_, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.posts.models import Post
from src.posts.schemas import PostCreate, PostUpdate, PostFilters, PostSummary
from src.posts.exceptions import PostNotFoundError, PostSlugConflictError
from src.users.models import User


class PostService:
    """Service class for post management operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_post(self, post_data: PostCreate, creator: User) -> Post:
        """
        Create a new post with metadata.
        
        Args:
            post_data: Post creation data
            creator: User creating the post
            
        Returns:
            Created post
            
        Raises:
            PostSlugConflictError: If generated slug already exists
        """
        # Generate slug from title
        base_slug = Post.generate_slug(post_data.title)
        slug = await self._ensure_unique_slug(base_slug)
        
        # Create post instance
        post = Post(
            title=post_data.title,
            content=post_data.content,
            slug=slug,
            is_published=post_data.is_published,
            creator_id=creator.id,
            published_at=datetime.utcnow() if post_data.is_published else None
        )
        
        self.db.add(post)
        await self.db.commit()
        await self.db.refresh(post)
        
        return post
    
    async def get_post_by_id(self, post_id: UUID, include_unpublished: bool = False) -> Optional[Post]:
        """
        Get a post by ID.
        
        Args:
            post_id: Post ID
            include_unpublished: Whether to include unpublished posts
            
        Returns:
            Post if found, None otherwise
        """
        stmt = select(Post).options(selectinload(Post.creator)).where(Post.id == post_id)
        
        if not include_unpublished:
            stmt = stmt.where(Post.is_published == True)
        
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_post_by_slug(self, slug: str, include_unpublished: bool = False) -> Optional[Post]:
        """
        Get a post by slug.
        
        Args:
            slug: Post slug
            include_unpublished: Whether to include unpublished posts
            
        Returns:
            Post if found, None otherwise
        """
        stmt = select(Post).options(selectinload(Post.creator)).where(Post.slug == slug)
        
        if not include_unpublished:
            stmt = stmt.where(Post.is_published == True)
        
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def update_post(self, post: Post, post_data: PostUpdate) -> Post:
        """
        Update an existing post.
        
        Args:
            post: Post to update
            post_data: Update data
            
        Returns:
            Updated post
            
        Raises:
            PostSlugConflictError: If new title generates conflicting slug
        """
        # Track if we need to update slug
        slug_updated = False
        
        # Update fields if provided
        if post_data.title is not None:
            # Generate new slug if title changed
            if post_data.title != post.title:
                base_slug = Post.generate_slug(post_data.title)
                new_slug = await self._ensure_unique_slug(base_slug, exclude_post_id=post.id)
                post.slug = new_slug
                slug_updated = True
            post.title = post_data.title
        
        if post_data.content is not None:
            post.content = post_data.content
        
        if post_data.is_published is not None:
            # Handle publication status change
            if post_data.is_published and not post.is_published:
                # Publishing the post
                post.published_at = datetime.utcnow()
            elif not post_data.is_published and post.is_published:
                # Unpublishing the post
                post.published_at = None
            post.is_published = post_data.is_published
        
        await self.db.commit()
        await self.db.refresh(post)
        
        return post
    
    async def delete_post(self, post: Post) -> None:
        """
        Delete a post.
        
        Args:
            post: Post to delete
        """
        await self.db.delete(post)
        await self.db.commit()
    
    async def get_posts_paginated(
        self,
        page: int = 1,
        per_page: int = 10,
        filters: Optional[PostFilters] = None,
        current_user: Optional[User] = None
    ) -> Tuple[List[Post], int]:
        """
        Get paginated list of posts with filtering.
        
        Args:
            page: Page number (1-based)
            per_page: Number of posts per page
            filters: Optional filters to apply
            current_user: Current user for access control
            
        Returns:
            Tuple of (posts, total_count)
        """
        # Build base query
        stmt = select(Post).options(selectinload(Post.creator))
        
        # Apply filters
        if filters:
            if filters.published_only:
                stmt = stmt.where(Post.is_published == True)
            
            if filters.creator_id:
                stmt = stmt.where(Post.creator_id == filters.creator_id)
            
            if filters.search:
                search_term = f"%{filters.search}%"
                stmt = stmt.where(
                    or_(
                        Post.title.ilike(search_term),
                        Post.content.ilike(search_term)
                    )
                )
        else:
            # Default to published posts only for public access
            if current_user is None:
                stmt = stmt.where(Post.is_published == True)
        
        # Handle access control for unpublished posts
        if current_user and (not filters or not filters.published_only):
            # Users can see their own unpublished posts
            # Creators can see all posts
            if not current_user.is_creator:
                stmt = stmt.where(
                    or_(
                        Post.is_published == True,
                        Post.creator_id == current_user.id
                    )
                )
        
        # Get total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total_count = total_result.scalar()
        
        # Apply pagination and ordering
        stmt = stmt.order_by(desc(Post.created_at))
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)
        
        # Execute query
        result = await self.db.execute(stmt)
        posts = result.scalars().all()
        
        return list(posts), total_count
    
    async def get_posts_by_creator(
        self,
        creator_id: UUID,
        page: int = 1,
        per_page: int = 10,
        include_unpublished: bool = False
    ) -> Tuple[List[Post], int]:
        """
        Get posts by a specific creator.
        
        Args:
            creator_id: Creator's user ID
            page: Page number (1-based)
            per_page: Number of posts per page
            include_unpublished: Whether to include unpublished posts
            
        Returns:
            Tuple of (posts, total_count)
        """
        # Build query
        stmt = select(Post).options(selectinload(Post.creator)).where(Post.creator_id == creator_id)
        
        if not include_unpublished:
            stmt = stmt.where(Post.is_published == True)
        
        # Get total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total_count = total_result.scalar()
            
        # Apply pagination and ordering
        stmt = stmt.order_by(desc(Post.created_at))
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)
        
        # Execute query
        result = await self.db.execute(stmt)
        posts = result.scalars().all()
        
        return list(posts), total_count
    
    async def _ensure_unique_slug(self, base_slug: str, exclude_post_id: Optional[UUID] = None) -> str:
        """
        Ensure slug is unique by appending numbers if necessary.
        
        Args:
            base_slug: Base slug to check
            exclude_post_id: Post ID to exclude from uniqueness check (for updates)
            
        Returns:
            Unique slug
        """
        slug = base_slug
        counter = 1
        
        while True:
            # Check if slug exists
            stmt = select(Post.id).where(Post.slug == slug)
            if exclude_post_id:
                stmt = stmt.where(Post.id != exclude_post_id)
            
            result = await self.db.execute(stmt)
            existing_post = result.scalar_one_or_none()
            
            if existing_post is None:
                return slug
            
            # Generate new slug with counter
            slug = f"{base_slug}-{counter}"
            counter += 1
            
            # Prevent infinite loop
            if counter > 1000:
                raise PostSlugConflictError(f"Unable to generate unique slug for: {base_slug}")
    
    async def is_post_owner(self, post: Post, user: User) -> bool:
        """
        Check if user is the owner of the post.
        
        Args:
            post: Post to check
            user: User to check
            
        Returns:
            True if user owns the post
        """
        return post.creator_id == user.id
    
    async def can_user_access_post(self, post: Post, user: Optional[User] = None) -> bool:
        """
        Check if user can access the post.
        
        Args:
            post: Post to check
            user: User to check (None for anonymous)
            
        Returns:
            True if user can access the post
        """
        # Published posts are accessible to everyone
        if post.is_published:
            return True
        
        # Unpublished posts are only accessible to:
        # 1. The post owner
        # 2. Users with creator privileges
        if user is None:
            return False
        
        return post.creator_id == user.id or user.is_creator
    
    def create_post_summary(self, post: Post) -> PostSummary:
        """
        Create a post summary from a post object.
        
        Args:
            post: Post object
            
        Returns:
            Post summary
        """
        # Create content preview (first 200 characters)
        content_preview = post.content[:200]
        if len(post.content) > 200:
            content_preview += "..."
        
        return PostSummary(
            id=post.id,
            title=post.title,
            slug=post.slug,
            is_published=post.is_published,
            published_at=post.published_at,
            created_at=post.created_at,
            creator=post.creator,
            content_preview=content_preview
        )