"""
Post management endpoints and routes.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_active_user, get_optional_current_user
from src.database import get_db_session
from src.posts.dependencies import (
    get_post_service,
    get_post_by_id,
    get_post_by_slug,
    get_owned_post_by_id,
    get_editable_post_by_id
)
from src.posts.models import Post
from src.posts.schemas import (
    PostCreate,
    PostUpdate,
    PostResponse,
    PostListResponse,
    PostFilters,
    PostSummary
)
from src.posts.service import PostService
from src.users.models import User

router = APIRouter(prefix="/posts", tags=["posts"])


@router.post(
    "/",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create New Post",
    description="Create a new post. Only authenticated users can create posts.",
    responses={
        201: {
            "description": "Post created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "title": "My First Blog Post",
                        "slug": "my-first-blog-post",
                        "content": "This is the content of my first blog post...",
                        "is_published": False,
                        "published_at": None,
                        "creator": {
                            "id": "456e7890-e89b-12d3-a456-426614174000",
                            "username": "john_doe",
                            "first_name": "John",
                            "last_name": "Doe",
                            "is_creator": False
                        },
                        "created_at": "2024-01-15T10:30:00Z",
                        "updated_at": None
                    }
                }
            }
        },
        401: {
            "description": "Authentication required",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Not authenticated"
                    }
                }
            }
        },
        422: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "example": {
                        "detail": [
                            {
                                "type": "value_error",
                                "loc": ["body", "title"],
                                "msg": "Title cannot be empty or only whitespace",
                                "input": "   "
                            }
                        ]
                    }
                }
            }
        }
    }
)
async def create_post(
    post_data: PostCreate,
    current_user: User = Depends(get_current_active_user),
    post_service: PostService = Depends(get_post_service)
) -> PostResponse:
    """
    Create a new post.
    
    Args:
        post_data: Post creation data
        current_user: Current authenticated user
        post_service: Post service instance
        
    Returns:
        Created post
    """
    post = await post_service.create_post(post_data, current_user)
    return PostResponse.model_validate(post)


@router.get(
    "/",
    response_model=PostListResponse,
    summary="Get Posts with Pagination",
    description="Get a paginated list of posts with optional filtering and search",
    responses={
        200: {
            "description": "Paginated list of posts",
            "content": {
                "application/json": {
                    "example": {
                        "posts": [
                            {
                                "id": "123e4567-e89b-12d3-a456-426614174000",
                                "title": "Introduction to FastAPI",
                                "slug": "introduction-to-fastapi",
                                "is_published": True,
                                "published_at": "2024-01-15T10:30:00Z",
                                "created_at": "2024-01-15T09:00:00Z",
                                "creator": {
                                    "id": "456e7890-e89b-12d3-a456-426614174000",
                                    "username": "john_doe",
                                    "first_name": "John",
                                    "last_name": "Doe",
                                    "is_creator": True
                                },
                                "content_preview": "FastAPI is a modern, fast web framework for building APIs with Python..."
                            }
                        ],
                        "total": 42,
                        "page": 1,
                        "per_page": 10,
                        "total_pages": 5
                    }
                }
            }
        },
        422: {
            "description": "Invalid query parameters",
            "content": {
                "application/json": {
                    "example": {
                        "detail": [
                            {
                                "type": "greater_than_equal",
                                "loc": ["query", "page"],
                                "msg": "Input should be greater than or equal to 1",
                                "input": 0
                            }
                        ]
                    }
                }
            }
        }
    }
)
async def get_posts(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    per_page: int = Query(10, ge=1, le=100, description="Number of posts per page"),
    published_only: bool = Query(True, description="Show only published posts"),
    creator_id: Optional[UUID] = Query(None, description="Filter by creator ID"),
    search: Optional[str] = Query(None, min_length=1, max_length=100, description="Search in title and content"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    post_service: PostService = Depends(get_post_service)
) -> PostListResponse:
    """
    Get paginated list of posts with filtering.
    
    Args:
        page: Page number (1-based)
        per_page: Number of posts per page
        published_only: Whether to show only published posts
        creator_id: Optional creator ID filter
        search: Optional search query
        current_user: Current user (optional)
        post_service: Post service instance
        
    Returns:
        Paginated list of posts
    """
    # Create filters
    filters = PostFilters(
        published_only=published_only,
        creator_id=creator_id,
        search=search
    )
    
    # Get posts
    posts, total_count = await post_service.get_posts_paginated(
        page=page,
        per_page=per_page,
        filters=filters,
        current_user=current_user
    )
    
    # Convert to summaries
    post_summaries = [post_service.create_post_summary(post) for post in posts]
    
    # Calculate pagination info
    total_pages = (total_count + per_page - 1) // per_page
    
    return PostListResponse(
        posts=post_summaries,
        total=total_count,
        page=page,
        per_page=per_page,
        total_pages=total_pages
    )


@router.get(
    "/my",
    response_model=PostListResponse,
    summary="Get current user's posts",
    description="Get a paginated list of the current user's posts (including unpublished)."
)
async def get_my_posts(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    per_page: int = Query(10, ge=1, le=100, description="Number of posts per page"),
    current_user: User = Depends(get_current_active_user),
    post_service: PostService = Depends(get_post_service)
) -> PostListResponse:
    """
    Get current user's posts with pagination.
    
    Args:
        page: Page number (1-based)
        per_page: Number of posts per page
        current_user: Current authenticated user
        post_service: Post service instance
        
    Returns:
        Paginated list of user's posts
    """
    # Get user's posts (including unpublished)
    posts, total_count = await post_service.get_posts_by_creator(
        creator_id=current_user.id,
        page=page,
        per_page=per_page,
        include_unpublished=True
    )
    
    # Convert to summaries
    post_summaries = [post_service.create_post_summary(post) for post in posts]
    
    # Calculate pagination info
    total_pages = (total_count + per_page - 1) // per_page
    
    return PostListResponse(
        posts=post_summaries,
        total=total_count,
        page=page,
        per_page=per_page,
        total_pages=total_pages
    )


@router.get(
    "/creator/{creator_id}",
    response_model=PostListResponse,
    summary="Get posts by creator",
    description="Get a paginated list of posts by a specific creator."
)
async def get_posts_by_creator(
    creator_id: UUID,
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    per_page: int = Query(10, ge=1, le=100, description="Number of posts per page"),
    current_user: Optional[User] = Depends(get_optional_current_user),
    post_service: PostService = Depends(get_post_service)
) -> PostListResponse:
    """
    Get posts by a specific creator.
    
    Args:
        creator_id: Creator's user ID
        page: Page number (1-based)
        per_page: Number of posts per page
        current_user: Current user (optional)
        post_service: Post service instance
        
    Returns:
        Paginated list of creator's posts
    """
    # Determine if we should include unpublished posts
    # Only if current user is the creator or has creator privileges
    include_unpublished = (
        current_user is not None and 
        (current_user.id == creator_id or current_user.is_creator)
    )
    
    # Get creator's posts
    posts, total_count = await post_service.get_posts_by_creator(
        creator_id=creator_id,
        page=page,
        per_page=per_page,
        include_unpublished=include_unpublished
    )
    
    # Convert to summaries
    post_summaries = [post_service.create_post_summary(post) for post in posts]
    
    # Calculate pagination info
    total_pages = (total_count + per_page - 1) // per_page
    
    return PostListResponse(
        posts=post_summaries,
        total=total_count,
        page=page,
        per_page=per_page,
        total_pages=total_pages
    )


@router.get(
    "/{post_id}",
    response_model=PostResponse,
    summary="Get post by ID",
    description="Get a specific post by its ID."
)
async def get_post(
    post: Post = Depends(get_post_by_id)
) -> PostResponse:
    """
    Get a post by ID.
    
    Args:
        post: Post from dependency
        
    Returns:
        Post details
    """
    return PostResponse.model_validate(post)


@router.get(
    "/slug/{slug}",
    response_model=PostResponse,
    summary="Get post by slug",
    description="Get a specific post by its slug."
)
async def get_post_by_slug_endpoint(
    post: Post = Depends(get_post_by_slug)
) -> PostResponse:
    """
    Get a post by slug.
    
    Args:
        post: Post from dependency
        
    Returns:
        Post details
    """
    return PostResponse.model_validate(post)


@router.put(
    "/{post_id}",
    response_model=PostResponse,
    summary="Update post",
    description="Update a post. Only the post owner or creators can update posts."
)
async def update_post(
    post_data: PostUpdate,
    post: Post = Depends(get_editable_post_by_id),
    post_service: PostService = Depends(get_post_service)
) -> PostResponse:
    """
    Update a post.
    
    Args:
        post_data: Post update data
        post: Post from dependency (with edit permission check)
        post_service: Post service instance
        
    Returns:
        Updated post
    """
    updated_post = await post_service.update_post(post, post_data)
    return PostResponse.model_validate(updated_post)


@router.patch(
    "/{post_id}/publish",
    response_model=PostResponse,
    summary="Publish post",
    description="Publish a post. Only the post owner can publish their posts."
)
async def publish_post(
    post: Post = Depends(get_owned_post_by_id),
    post_service: PostService = Depends(get_post_service)
) -> PostResponse:
    """
    Publish a post.
    
    Args:
        post: Post from dependency (with ownership check)
        post_service: Post service instance
        
    Returns:
        Published post
    """
    if post.is_published:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Post is already published"
        )
    
    # Update post to published
    post_data = PostUpdate(is_published=True)
    updated_post = await post_service.update_post(post, post_data)
    return PostResponse.model_validate(updated_post)


@router.patch(
    "/{post_id}/unpublish",
    response_model=PostResponse,
    summary="Unpublish post",
    description="Unpublish a post. Only the post owner can unpublish their posts."
)
async def unpublish_post(
    post: Post = Depends(get_owned_post_by_id),
    post_service: PostService = Depends(get_post_service)
) -> PostResponse:
    """
    Unpublish a post.
    
    Args:
        post: Post from dependency (with ownership check)
        post_service: Post service instance
        
    Returns:
        Unpublished post
    """
    if not post.is_published:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Post is already unpublished"
        )
    
    # Update post to unpublished
    post_data = PostUpdate(is_published=False)
    updated_post = await post_service.update_post(post, post_data)
    return PostResponse.model_validate(updated_post)


@router.delete(
    "/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete post",
    description="Delete a post. Only the post owner or creators can delete posts."
)
async def delete_post(
    post: Post = Depends(get_editable_post_by_id),
    post_service: PostService = Depends(get_post_service)
) -> None:
    """
    Delete a post.
    
    Args:
        post: Post from dependency (with edit permission check)
        post_service: Post service instance
    """
    await post_service.delete_post(post)