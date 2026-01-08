"""
Post dependencies for FastAPI dependency injection.
"""
from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status, Path
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_active_user, get_optional_current_user
from src.database import get_db_session
from src.posts.models import Post
from src.posts.service import PostService
from src.posts.exceptions import PostNotFoundError, PostAccessDeniedError, PostOwnershipError
from src.users.models import User


async def get_post_service(db: AsyncSession = Depends(get_db_session)) -> PostService:
    """
    Dependency to get post service instance.
    
    Args:
        db: Database session
        
    Returns:
        PostService instance
    """
    return PostService(db)


async def get_post_by_id(
    post_id: UUID = Path(..., description="Post ID"),
    post_service: PostService = Depends(get_post_service),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> Post:
    """
    Dependency to get a post by ID with access control.
    
    Args:
        post_id: Post ID from path parameter
        post_service: Post service instance
        current_user: Current user (optional for public posts)
        
    Returns:
        Post if found and accessible
        
    Raises:
        HTTPException: If post not found or access denied
    """
    # Get post (include unpublished if user is authenticated)
    include_unpublished = current_user is not None
    post = await post_service.get_post_by_id(post_id, include_unpublished=include_unpublished)
    
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    # Check access permissions
    if not await post_service.can_user_access_post(post, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this post"
        )
    
    return post


async def get_post_by_slug(
    slug: str = Path(..., description="Post slug"),
    post_service: PostService = Depends(get_post_service),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> Post:
    """
    Dependency to get a post by slug with access control.
    
    Args:
        slug: Post slug from path parameter
        post_service: Post service instance
        current_user: Current user (optional for public posts)
        
    Returns:
        Post if found and accessible
        
    Raises:
        HTTPException: If post not found or access denied
    """
    # Get post (include unpublished if user is authenticated)
    include_unpublished = current_user is not None
    post = await post_service.get_post_by_slug(slug, include_unpublished=include_unpublished)
    
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    # Check access permissions
    if not await post_service.can_user_access_post(post, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this post"
        )
    
    return post


async def get_owned_post_by_id(
    post_id: UUID = Path(..., description="Post ID"),
    post_service: PostService = Depends(get_post_service),
    current_user: User = Depends(get_current_active_user)
) -> Post:
    """
    Dependency to get a post by ID that the current user owns.
    
    Args:
        post_id: Post ID from path parameter
        post_service: Post service instance
        current_user: Current authenticated user
        
    Returns:
        Post if found and owned by user
        
    Raises:
        HTTPException: If post not found or not owned by user
    """
    # Get post (include unpublished since user is authenticated)
    post = await post_service.get_post_by_id(post_id, include_unpublished=True)
    
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    # Check ownership
    if not await post_service.is_post_owner(post, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the owner of this post"
        )
    
    return post


async def get_editable_post_by_id(
    post_id: UUID = Path(..., description="Post ID"),
    post_service: PostService = Depends(get_post_service),
    current_user: User = Depends(get_current_active_user)
) -> Post:
    """
    Dependency to get a post by ID that the current user can edit.
    Users can edit their own posts, creators can edit any post.
    
    Args:
        post_id: Post ID from path parameter
        post_service: Post service instance
        current_user: Current authenticated user
        
    Returns:
        Post if found and editable by user
        
    Raises:
        HTTPException: If post not found or not editable by user
    """
    # Get post (include unpublished since user is authenticated)
    post = await post_service.get_post_by_id(post_id, include_unpublished=True)
    
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    # Check edit permissions (owner or creator)
    if not (await post_service.is_post_owner(post, current_user) or current_user.is_creator):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to edit this post"
        )
    
    return post


async def get_owned_post_by_slug(
    slug: str = Path(..., description="Post slug"),
    post_service: PostService = Depends(get_post_service),
    current_user: User = Depends(get_current_active_user)
) -> Post:
    """
    Dependency to get a post by slug that the current user owns.
    
    Args:
        slug: Post slug from path parameter
        post_service: Post service instance
        current_user: Current authenticated user
        
    Returns:
        Post if found and owned by user
        
    Raises:
        HTTPException: If post not found or not owned by user
    """
    # Get post (include unpublished since user is authenticated)
    post = await post_service.get_post_by_slug(slug, include_unpublished=True)
    
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    # Check ownership
    if not await post_service.is_post_owner(post, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the owner of this post"
        )
    
    return post


def require_post_owner(post: Post):
    """
    Dependency factory to require post ownership.
    
    Args:
        post: Post to check ownership for
        
    Returns:
        Dependency function that validates ownership
    """
    async def _require_post_owner(
        current_user: User = Depends(get_current_active_user)
    ) -> User:
        if post.creator_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not the owner of this post"
            )
        return current_user
    
    return _require_post_owner


def require_post_edit_permission(post: Post):
    """
    Dependency factory to require post edit permission.
    Users can edit their own posts, creators can edit any post.
    
    Args:
        post: Post to check edit permission for
        
    Returns:
        Dependency function that validates edit permission
    """
    async def _require_post_edit_permission(
        current_user: User = Depends(get_current_active_user)
    ) -> User:
        if post.creator_id != current_user.id and not current_user.is_creator:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to edit this post"
            )
        return current_user
    
    return _require_post_edit_permission


async def validate_post_exists(
    post_id: UUID,
    post_service: PostService = Depends(get_post_service)
) -> Post:
    """
    Validate that a post exists by ID.
    
    Args:
        post_id: Post ID to validate
        post_service: Post service instance
        
    Returns:
        Post if found
        
    Raises:
        HTTPException: If post not found
    """
    post = await post_service.get_post_by_id(post_id, include_unpublished=True)
    
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    return post