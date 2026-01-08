"""
Authentication business logic and services.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.auth.models import RefreshToken
from src.auth.utils import (
    hash_password, 
    verify_password, 
    create_access_token, 
    create_refresh_token,
    get_token_expiry
)
from src.auth.exceptions import AuthenticationError, AuthorizationError
from src.users.models import User
from src.config import settings


class AuthService:
    """Authentication service for handling login, token management, and user authentication."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """
        Authenticate a user with email and password.
        
        Args:
            email: User's email address
            password: Plain text password
            
        Returns:
            User object if authentication successful, None otherwise
        """
        # Find user by email
        stmt = select(User).where(User.email == email, User.is_active == True)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            return None
            
        # Verify password
        if not verify_password(password, user.hashed_password):
            return None
            
        return user
    
    async def create_tokens(self, user: User) -> Tuple[str, str]:
        """
        Create access and refresh tokens for a user.
        
        Args:
            user: User object to create tokens for
            
        Returns:
            Tuple of (access_token, refresh_token)
        """
        # Create access token
        access_token_data = {
            "sub": str(user.id),
            "email": user.email,
            "username": user.username,
            "is_creator": user.is_creator
        }
        access_token = create_access_token(access_token_data)
        
        # Create refresh token
        refresh_token_value = create_refresh_token()
        
        # Store refresh token in database
        refresh_token = RefreshToken(
            token=refresh_token_value,
            user_id=user.id,
            expires_at=get_token_expiry(timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
        )
        
        self.db.add(refresh_token)
        await self.db.commit()
        
        return access_token, refresh_token_value
    
    async def refresh_access_token(self, refresh_token: str) -> Optional[str]:
        """
        Create a new access token using a refresh token.
        
        Args:
            refresh_token: Refresh token string
            
        Returns:
            New access token if refresh token is valid, None otherwise
        """
        # Find refresh token in database
        stmt = (
            select(RefreshToken)
            .options(selectinload(RefreshToken.user))
            .where(
                RefreshToken.token == refresh_token,
                RefreshToken.expires_at > datetime.now(timezone.utc)
            )
        )
        result = await self.db.execute(stmt)
        token_record = result.scalar_one_or_none()
        
        if not token_record or not token_record.user.is_active:
            return None
        
        # Create new access token
        access_token_data = {
            "sub": str(token_record.user.id),
            "email": token_record.user.email,
            "username": token_record.user.username,
            "is_creator": token_record.user.is_creator
        }
        
        return create_access_token(access_token_data)
    
    async def revoke_refresh_token(self, refresh_token: str) -> bool:
        """
        Revoke a refresh token (logout).
        
        Args:
            refresh_token: Refresh token to revoke
            
        Returns:
            True if token was revoked, False if not found
        """
        stmt = delete(RefreshToken).where(RefreshToken.token == refresh_token)
        result = await self.db.execute(stmt)
        await self.db.commit()
        
        return result.rowcount > 0
    
    async def revoke_all_user_tokens(self, user_id: UUID) -> int:
        """
        Revoke all refresh tokens for a user (logout from all devices).
        
        Args:
            user_id: User ID to revoke tokens for
            
        Returns:
            Number of tokens revoked
        """
        stmt = delete(RefreshToken).where(RefreshToken.user_id == user_id)
        result = await self.db.execute(stmt)
        await self.db.commit()
        
        return result.rowcount
    
    async def cleanup_expired_tokens(self) -> int:
        """
        Clean up expired refresh tokens from the database.
        
        Returns:
            Number of expired tokens removed
        """
        stmt = delete(RefreshToken).where(
            RefreshToken.expires_at <= datetime.now(timezone.utc)
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        
        return result.rowcount
    
    async def login(self, email: str, password: str) -> Tuple[str, str]:
        """
        Complete login flow: authenticate user and create tokens.
        
        Args:
            email: User's email address
            password: Plain text password
            
        Returns:
            Tuple of (access_token, refresh_token)
            
        Raises:
            AuthenticationError: If credentials are invalid
        """
        user = await self.authenticate_user(email, password)
        if not user:
            raise AuthenticationError("Invalid credentials")
        
        return await self.create_tokens(user)
    
    async def logout(self, refresh_token: str) -> bool:
        """
        Logout user by revoking refresh token.
        
        Args:
            refresh_token: Refresh token to revoke
            
        Returns:
            True if logout successful
        """
        return await self.revoke_refresh_token(refresh_token)