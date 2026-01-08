"""
User management business logic and services.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from src.auth.utils import hash_password, verify_password
from src.users.models import User
from src.users.schemas import UserCreate, UserUpdate, PasswordUpdate
from src.users.exceptions import (
    UserNotFoundError, 
    EmailAlreadyExistsError, 
    UsernameAlreadyExistsError,
    InvalidPasswordError
)


class UserService:
    """User management service for handling user operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_user(self, user_data: UserCreate) -> User:
        """
        Create a new user with validation.
        
        Args:
            user_data: User creation data
            
        Returns:
            Created user object
            
        Raises:
            EmailAlreadyExistsError: If email is already taken
            UsernameAlreadyExistsError: If username is already taken
        """
        # Check if email already exists
        email_stmt = select(User).where(User.email == user_data.email)
        email_result = await self.db.execute(email_stmt)
        if email_result.scalar_one_or_none():
            raise EmailAlreadyExistsError(user_data.email)
        
        # Check if username already exists
        username_stmt = select(User).where(User.username == user_data.username)
        username_result = await self.db.execute(username_stmt)
        if username_result.scalar_one_or_none():
            raise UsernameAlreadyExistsError(user_data.username)
        
        # Hash password
        hashed_password = hash_password(user_data.password)
        
        # Create user
        user = User(
            email=user_data.email,
            username=user_data.username,
            hashed_password=hashed_password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            is_active=True,
            is_creator=False
        )
        
        try:
            self.db.add(user)
            await self.db.commit()
            await self.db.refresh(user)
            return user
        except IntegrityError as e:
            await self.db.rollback()
            # Handle race conditions where email/username was taken between checks
            if "email" in str(e.orig):
                raise EmailAlreadyExistsError(user_data.email)
            elif "username" in str(e.orig):
                raise UsernameAlreadyExistsError(user_data.username)
            else:
                raise
    
    async def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        """
        Get user by ID.
        
        Args:
            user_id: User ID to search for
            
        Returns:
            User object if found, None otherwise
        """
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            email: Email address to search for
            
        Returns:
            User object if found, None otherwise
        """
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.
        
        Args:
            username: Username to search for
            
        Returns:
            User object if found, None otherwise
        """
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def update_user_profile(self, user_id: UUID, update_data: UserUpdate) -> User:
        """
        Update user profile information.
        
        Args:
            user_id: ID of user to update
            update_data: Profile update data
            
        Returns:
            Updated user object
            
        Raises:
            UserNotFoundError: If user doesn't exist
            EmailAlreadyExistsError: If new email is already taken
            UsernameAlreadyExistsError: If new username is already taken
        """
        # Get existing user
        user = await self.get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        
        # Check for email conflicts if email is being updated
        if update_data.email and update_data.email != user.email:
            email_stmt = select(User).where(
                and_(User.email == update_data.email, User.id != user_id)
            )
            email_result = await self.db.execute(email_stmt)
            if email_result.scalar_one_or_none():
                raise EmailAlreadyExistsError(update_data.email)
        
        # Check for username conflicts if username is being updated
        if update_data.username and update_data.username != user.username:
            username_stmt = select(User).where(
                and_(User.username == update_data.username, User.id != user_id)
            )
            username_result = await self.db.execute(username_stmt)
            if username_result.scalar_one_or_none():
                raise UsernameAlreadyExistsError(update_data.username)
        
        # Update fields that are provided
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(user, field, value)
        
        try:
            await self.db.commit()
            await self.db.refresh(user)
            return user
        except IntegrityError as e:
            await self.db.rollback()
            # Handle race conditions
            if "email" in str(e.orig):
                raise EmailAlreadyExistsError(update_data.email)
            elif "username" in str(e.orig):
                raise UsernameAlreadyExistsError(update_data.username)
            else:
                raise
    
    async def update_user_password(self, user_id: UUID, password_data: PasswordUpdate) -> User:
        """
        Update user password with current password verification.
        
        Args:
            user_id: ID of user to update
            password_data: Password update data
            
        Returns:
            Updated user object
            
        Raises:
            UserNotFoundError: If user doesn't exist
            InvalidPasswordError: If current password is incorrect
        """
        # Get existing user
        user = await self.get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        
        # Verify current password
        if not verify_password(password_data.current_password, user.hashed_password):
            raise InvalidPasswordError()
        
        # Hash new password
        user.hashed_password = hash_password(password_data.new_password)
        
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def deactivate_user(self, user_id: UUID) -> User:
        """
        Deactivate a user account.
        
        Args:
            user_id: ID of user to deactivate
            
        Returns:
            Updated user object
            
        Raises:
            UserNotFoundError: If user doesn't exist
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        
        user.is_active = False
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def activate_user(self, user_id: UUID) -> User:
        """
        Activate a user account.
        
        Args:
            user_id: ID of user to activate
            
        Returns:
            Updated user object
            
        Raises:
            UserNotFoundError: If user doesn't exist
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        
        user.is_active = True
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def search_users(
        self, 
        query: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_creator: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[User]:
        """
        Search and filter users.
        
        Args:
            query: Search query for username, first_name, or last_name
            is_active: Filter by active status
            is_creator: Filter by creator status
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of matching users
        """
        stmt = select(User)
        
        # Build where conditions
        conditions = []
        
        if query:
            search_term = f"%{query}%"
            conditions.append(
                or_(
                    User.username.ilike(search_term),
                    User.first_name.ilike(search_term),
                    User.last_name.ilike(search_term),
                    func.concat(User.first_name, ' ', User.last_name).ilike(search_term)
                )
            )
        
        if is_active is not None:
            conditions.append(User.is_active == is_active)
        
        if is_creator is not None:
            conditions.append(User.is_creator == is_creator)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
        
        # Add ordering, limit, and offset
        stmt = stmt.order_by(User.created_at.desc()).limit(limit).offset(offset)
        
        result = await self.db.execute(stmt)
        return result.scalars().all()
    
    async def get_user_count(
        self,
        query: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_creator: Optional[bool] = None
    ) -> int:
        """
        Get count of users matching search criteria.
        
        Args:
            query: Search query for username, first_name, or last_name
            is_active: Filter by active status
            is_creator: Filter by creator status
            
        Returns:
            Count of matching users
        """
        stmt = select(func.count(User.id))
        
        # Build where conditions (same as search_users)
        conditions = []
        
        if query:
            search_term = f"%{query}%"
            conditions.append(
                or_(
                    User.username.ilike(search_term),
                    User.first_name.ilike(search_term),
                    User.last_name.ilike(search_term),
                    func.concat(User.first_name, ' ', User.last_name).ilike(search_term)
                )
            )
        
        if is_active is not None:
            conditions.append(User.is_active == is_active)
        
        if is_creator is not None:
            conditions.append(User.is_creator == is_creator)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
        
        result = await self.db.execute(stmt)
        return result.scalar()
    
    async def promote_to_creator(self, user_id: UUID) -> User:
        """
        Promote user to creator status.
        
        Args:
            user_id: ID of user to promote
            
        Returns:
            Updated user object
            
        Raises:
            UserNotFoundError: If user doesn't exist
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        
        user.is_creator = True
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def revoke_creator_status(self, user_id: UUID) -> User:
        """
        Revoke creator status from user.
        
        Args:
            user_id: ID of user to demote
            
        Returns:
            Updated user object
            
        Raises:
            UserNotFoundError: If user doesn't exist
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)
        
        user.is_creator = False
        await self.db.commit()
        await self.db.refresh(user)
        return user