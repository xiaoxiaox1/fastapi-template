"""
User management endpoints and routes.
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.users.models import User
from src.users.schemas import (
    UserCreate, 
    UserUpdate, 
    UserResponse, 
    UserPublic, 
    PasswordUpdate
)
from src.users.service import UserService
from src.users.dependencies import (
    get_user_service,
    get_user_by_id,
    verify_profile_ownership,
    verify_profile_access,
    validate_user_update_permissions,
    validate_admin_operation,
    require_creator_privileges
)
from src.users.exceptions import (
    EmailAlreadyExistsError,
    UsernameAlreadyExistsError,
    InvalidPasswordError,
    UserNotFoundError
)
from src.auth.dependencies import get_current_active_user, get_optional_current_user


router = APIRouter(prefix="/users", tags=["users"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register New User",
    description="Create a new user account with email, username, and password",
    responses={
        201: {
            "description": "User created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "email": "john.doe@example.com",
                        "username": "john_doe",
                        "first_name": "John",
                        "last_name": "Doe",
                        "is_active": True,
                        "is_creator": False,
                        "created_at": "2024-01-15T10:30:00Z",
                        "updated_at": None
                    }
                }
            }
        },
        409: {
            "description": "Email or username already exists",
            "content": {
                "application/json": {
                    "examples": {
                        "email_exists": {
                            "summary": "Email already exists",
                            "value": {
                                "detail": "Email already registered"
                            }
                        },
                        "username_exists": {
                            "summary": "Username already exists",
                            "value": {
                                "detail": "Username already taken"
                            }
                        }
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
                                "loc": ["body", "password"],
                                "msg": "Password must contain at least one uppercase letter",
                                "input": "weakpassword"
                            }
                        ]
                    }
                }
            }
        }
    }
)
async def register_user(
    user_data: UserCreate,
    user_service: UserService = Depends(get_user_service)
) -> UserResponse:
    """
    Register a new user account.
    
    - **email**: Valid email address (must be unique)
    - **username**: Unique username (3-50 characters, alphanumeric, underscore, hyphen)
    - **password**: Strong password (minimum 8 characters with uppercase, lowercase, digit)
    - **first_name**: User's first name
    - **last_name**: User's last name
    
    Returns the created user information (without password).
    """
    try:
        user = await user_service.create_user(user_data)
        return UserResponse.model_validate(user)
    except EmailAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except UsernameAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get Current User Profile",
    description="Get the profile information of the currently authenticated user",
    responses={
        200: {
            "description": "Current user profile",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "email": "john.doe@example.com",
                        "username": "john_doe",
                        "first_name": "John",
                        "last_name": "Doe",
                        "is_active": True,
                        "is_creator": False,
                        "created_at": "2024-01-15T10:30:00Z",
                        "updated_at": "2024-01-16T14:20:00Z"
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
        }
    }
)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user)
) -> UserResponse:
    """
    Get the current user's profile information.
    
    Requires authentication. Returns the authenticated user's profile data.
    """
    return UserResponse.model_validate(current_user)


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update current user profile",
    description="Update the profile information of the currently authenticated user"
)
async def update_current_user_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service)
) -> UserResponse:
    """
    Update the current user's profile information.
    
    - **email**: New email address (optional, must be unique if provided)
    - **username**: New username (optional, must be unique if provided)
    - **first_name**: New first name (optional)
    - **last_name**: New last name (optional)
    
    Only provided fields will be updated.
    """
    try:
        updated_user = await user_service.update_user_profile(current_user.id, update_data)
        return UserResponse.model_validate(updated_user)
    except EmailAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except UsernameAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )


@router.put(
    "/me/password",
    response_model=dict,
    summary="Update current user password",
    description="Update the password of the currently authenticated user"
)
async def update_current_user_password(
    password_data: PasswordUpdate,
    current_user: User = Depends(get_current_active_user),
    user_service: UserService = Depends(get_user_service)
) -> dict:
    """
    Update the current user's password.
    
    - **current_password**: Current password for verification
    - **new_password**: New password (must meet strength requirements)
    
    Requires the current password for security verification.
    """
    try:
        await user_service.update_user_password(current_user.id, password_data)
        return {"message": "Password updated successfully"}
    except InvalidPasswordError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/{user_id}",
    response_model=UserPublic,
    summary="Get user profile by ID",
    description="Get public profile information for a specific user"
)
async def get_user_profile(
    user: User = Depends(get_user_by_id),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> UserPublic:
    """
    Get a user's public profile information.
    
    Returns limited public information about the user.
    Authentication is optional - some information may be restricted for unauthenticated users.
    """
    return UserPublic.model_validate(user)


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user profile (Admin)",
    description="Update a user's profile information (requires creator privileges or self-update)"
)
async def update_user_profile(
    update_data: UserUpdate,
    user_permissions: tuple[User, User] = Depends(validate_user_update_permissions),
    user_service: UserService = Depends(get_user_service)
) -> UserResponse:
    """
    Update a user's profile information.
    
    Users can update their own profiles.
    Creators can update any user's profile.
    
    - **email**: New email address (optional, must be unique if provided)
    - **username**: New username (optional, must be unique if provided)
    - **first_name**: New first name (optional)
    - **last_name**: New last name (optional)
    """
    target_user, current_user = user_permissions
    
    try:
        updated_user = await user_service.update_user_profile(target_user.id, update_data)
        return UserResponse.model_validate(updated_user)
    except EmailAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except UsernameAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )


@router.get(
    "/",
    response_model=List[UserPublic],
    summary="Search users",
    description="Search and filter users with pagination"
)
async def search_users(
    query: Optional[str] = Query(None, description="Search query for username or name"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    is_creator: Optional[bool] = Query(None, description="Filter by creator status"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    user_service: UserService = Depends(get_user_service),
    current_user: Optional[User] = Depends(get_optional_current_user)
) -> List[UserPublic]:
    """
    Search and filter users.
    
    - **query**: Search in username, first name, last name, or full name
    - **is_active**: Filter by active status (optional)
    - **is_creator**: Filter by creator status (optional)
    - **limit**: Maximum results per page (1-100, default 50)
    - **offset**: Number of results to skip for pagination
    
    Authentication is optional. Returns public user information.
    """
    users = await user_service.search_users(
        query=query,
        is_active=is_active,
        is_creator=is_creator,
        limit=limit,
        offset=offset
    )
    
    return [UserPublic.model_validate(user) for user in users]


@router.get(
    "/search/count",
    response_model=dict,
    summary="Get user search count",
    description="Get the total count of users matching search criteria"
)
async def get_user_search_count(
    query: Optional[str] = Query(None, description="Search query for username or name"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    is_creator: Optional[bool] = Query(None, description="Filter by creator status"),
    user_service: UserService = Depends(get_user_service)
) -> dict:
    """
    Get the total count of users matching search criteria.
    
    Useful for pagination calculations.
    """
    count = await user_service.get_user_count(
        query=query,
        is_active=is_active,
        is_creator=is_creator
    )
    
    return {"count": count}


# Admin endpoints (require creator privileges)

@router.post(
    "/{user_id}/activate",
    response_model=UserResponse,
    summary="Activate user account (Admin)",
    description="Activate a user account (requires creator privileges)"
)
async def activate_user_account(
    admin_permissions: tuple[User, User] = Depends(validate_admin_operation),
    user_service: UserService = Depends(get_user_service)
) -> UserResponse:
    """
    Activate a user account.
    
    Requires creator privileges. Cannot be used on your own account.
    """
    target_user, current_user = admin_permissions
    
    updated_user = await user_service.activate_user(target_user.id)
    return UserResponse.model_validate(updated_user)


@router.post(
    "/{user_id}/deactivate",
    response_model=UserResponse,
    summary="Deactivate user account (Admin)",
    description="Deactivate a user account (requires creator privileges)"
)
async def deactivate_user_account(
    admin_permissions: tuple[User, User] = Depends(validate_admin_operation),
    user_service: UserService = Depends(get_user_service)
) -> UserResponse:
    """
    Deactivate a user account.
    
    Requires creator privileges. Cannot be used on your own account.
    Deactivated users cannot log in or access protected resources.
    """
    target_user, current_user = admin_permissions
    
    updated_user = await user_service.deactivate_user(target_user.id)
    return UserResponse.model_validate(updated_user)


@router.post(
    "/{user_id}/promote",
    response_model=UserResponse,
    summary="Promote user to creator (Admin)",
    description="Grant creator privileges to a user (requires creator privileges)"
)
async def promote_user_to_creator(
    admin_permissions: tuple[User, User] = Depends(validate_admin_operation),
    user_service: UserService = Depends(get_user_service)
) -> UserResponse:
    """
    Promote a user to creator status.
    
    Requires creator privileges. Cannot be used on your own account.
    Creators have administrative privileges in the system.
    """
    target_user, current_user = admin_permissions
    
    updated_user = await user_service.promote_to_creator(target_user.id)
    return UserResponse.model_validate(updated_user)


@router.post(
    "/{user_id}/revoke-creator",
    response_model=UserResponse,
    summary="Revoke creator privileges (Admin)",
    description="Remove creator privileges from a user (requires creator privileges)"
)
async def revoke_creator_privileges(
    admin_permissions: tuple[User, User] = Depends(validate_admin_operation),
    user_service: UserService = Depends(get_user_service)
) -> UserResponse:
    """
    Revoke creator privileges from a user.
    
    Requires creator privileges. Cannot be used on your own account.
    The user will lose administrative privileges but remain active.
    """
    target_user, current_user = admin_permissions
    
    updated_user = await user_service.revoke_creator_status(target_user.id)
    return UserResponse.model_validate(updated_user)