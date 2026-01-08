#!/usr/bin/env python3
"""Test script to verify model imports work correctly."""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.getcwd())

try:
    from src.database import BaseModel, Base
    print("✓ BaseModel imported successfully")
    
    from src.users.models import User
    print("✓ User model imported successfully")
    
    from src.posts.models import Post
    print("✓ Post model imported successfully")
    
    from src.auth.models import RefreshToken
    print("✓ RefreshToken model imported successfully")
    
    print("\n✓ All models imported successfully!")
    print(f"User table name: {User.__tablename__}")
    print(f"Post table name: {Post.__tablename__}")
    print(f"RefreshToken table name: {RefreshToken.__tablename__}")
    
except Exception as e:
    print(f"✗ Error importing models: {e}")
    import traceback
    traceback.print_exc()