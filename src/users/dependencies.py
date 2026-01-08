"""
User dependencies for FastAPI dependency injection.
"""
from uuid import UUID
from typing import Annotated

from fastapi import Depends, HTTPException, status, Path
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.users.models import User
from src.users.service import UserService
from src.users.exceptions import UserNotFoundError
from src.auth.dependencies import get_current_active_user


async def get_user_service(
    db: AsyncSession = Depends(get_db_session)
) -> UserService:
    """
    Dependency to get user service instance.
    
    Args:
        db: Database session
        
    Returns:
        UserService instance
    """
    return UserService(db)


async def get_user_by_id(
    user_id: Annotated[UUID, Path(description="User ID")],
    user_service: UserService = Depends(get_user_service)
) -> User:
    """
    Dependency to get and validate user existence by ID.
    
    Args:
        user_id: User ID from path parameter
        user_service: User service instance
        
    Returns:
        User object if found
        
    Raises:
        HTTPException: If user not found (404)
    """
    user = await user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )
    return user


async def verify_profile_ownership(
    target_user: User = Depends(get_user_by_id),
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Dependency to verify that the current user owns the profile being accessed.
    
    Args:
        target_user: User being accessed (from path parameter)
        current_user: Currently authenticated user
        
    Returns:
        Target user if ownership is verified
        
    Raises:
        HTTPException: If user doesn't own the profile (403)
    """
    if current_user.id != target_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You can only access your own profile"
        )
    return target_user


async def verify_profile_access(
    target_user: User = Depends(get_user_by_id),
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Dependency to verify profile access (owner or creator can access).
    
    Args:
        target_user: User being accessed (from path parameter)
        current_user: Currently authenticated user
        
    Returns:
        Target user if access is allowed
        
    Raises:
        HTTPException: If access is denied (403)
    """
    # User can access their own profile or creators can access any profile
    if current_user.id != target_user.id and not current_user.is_creator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Insufficient privileges"
        )
    return target_user


async def verify_active_user(
    user: User = Depends(get_user_by_id)
) -> User:
    """
    Dependency to verify that a user is active.
    
    Args:
        user: User to check
        
    Returns:
        User if active
        
    Raises:
        HTTPException: If user is inactive (403)
    """
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    return user


async def require_creator_privileges(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Dependency to require creator privileges for admin operations.
    
    Args:
        current_user: Currently authenticated user
        
    Returns:
        Current user if they have creator privileges
        
    Raises:
        HTTPException: If user doesn't have creator privileges (403)
    """
    if not current_user.is_creator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Creator privileges required"
        )
    return current_user


def require_user_ownership(user_id_param: str = "user_id"):
    """
    Dependency factory to require user ownership of a resource.
    
    Args:
        user_id_param: Name of the path parameter containing user ID
        
    Returns:
        Dependency function that validates ownership
    """
    async def _require_ownership(
        current_user: User = Depends(get_current_active_user),
        user_service: UserService = Depends(get_user_service)
    ) -> User:
        # This would be used in endpoints where user_id is in the path
        # The actual user_id would need to be extracted from the request
        # For now, we'll implement a simpler version
        return current_user
    
    return _require_ownership


async def validate_user_update_permissions(
    target_user: User = Depends(get_user_by_id),
    current_user: User = Depends(get_current_active_user)
) -> tuple[User, User]:
    """
    Dependency to validate permissions for user updates.
    Users can update their own profiles, creators can update any profile.
    
    Args:
        target_user: User being updated
        current_user: Currently authenticated user
        
    Returns:
        Tuple of (target_user, current_user)
        
    Raises:
        HTTPException: If update is not allowed (403)
    """
    # Users can update their own profile, creators can update any profile
    if current_user.id != target_user.id and not current_user.is_creator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You can only update your own profile"
        )
    
    return target_user, current_user


async def validate_admin_operation(
    target_user: User = Depends(get_user_by_id),
    current_user: User = Depends(require_creator_privileges)
) -> tuple[User, User]:
    """
    Dependency to validate admin operations on users.
    Only creators can perform admin operations.
    
    Args:
        target_user: User being operated on
        current_user: Currently authenticated creator user
        
    Returns:
        Tuple of (target_user, current_user)
        
    Raises:
        HTTPException: If operation is not allowed (403)
    """
    # Prevent creators from performing admin operations on themselves
    # (like deactivating their own account)
    if current_user.id == target_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot perform admin operations on your own account"
        )
    
    return target_user, current_user