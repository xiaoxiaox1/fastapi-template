#!/usr/bin/env python3
"""
Database migration management script.
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from alembic.config import Config
from alembic import command
from src.database import engine, create_tables, drop_tables
from src.config import settings


def get_alembic_config() -> Config:
    """Get Alembic configuration."""
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", settings.get_database_url())
    return alembic_cfg


def create_migration(message: str, autogenerate: bool = True, offline: bool = False):
    """Create a new migration."""
    alembic_cfg = get_alembic_config()
    
    if offline:
        # Set offline mode for migration generation without database connection
        alembic_cfg.set_main_option("sqlalchemy.url", "postgresql://user:pass@localhost/dbname")
        # Create migration in offline mode
        import tempfile
        import os
        
        # Temporarily set environment variable for offline mode
        os.environ["ALEMBIC_OFFLINE"] = "1"
        try:
            command.revision(alembic_cfg, message=message, autogenerate=autogenerate)
        finally:
            if "ALEMBIC_OFFLINE" in os.environ:
                del os.environ["ALEMBIC_OFFLINE"]
    else:
        command.revision(alembic_cfg, message=message, autogenerate=autogenerate)
    
    print(f"Created migration: {message}")


def upgrade_database(revision: str = "head"):
    """Upgrade database to a specific revision."""
    alembic_cfg = get_alembic_config()
    command.upgrade(alembic_cfg, revision)
    print(f"Upgraded database to: {revision}")


def downgrade_database(revision: str):
    """Downgrade database to a specific revision."""
    alembic_cfg = get_alembic_config()
    command.downgrade(alembic_cfg, revision)
    print(f"Downgraded database to: {revision}")


def show_current_revision():
    """Show current database revision."""
    alembic_cfg = get_alembic_config()
    command.current(alembic_cfg)


def show_migration_history():
    """Show migration history."""
    alembic_cfg = get_alembic_config()
    command.history(alembic_cfg)


async def reset_database():
    """Reset database by dropping and recreating all tables."""
    print("Dropping all tables...")
    await drop_tables()
    print("Creating all tables...")
    await create_tables()
    print("Database reset complete")


async def init_database():
    """Initialize database with tables."""
    print("Creating all tables...")
    await create_tables()
    print("Database initialization complete")


def main():
    """Main CLI interface."""
    if len(sys.argv) < 2:
        print("Usage: python scripts/migrate.py <command> [args]")
        print("Commands:")
        print("  create <message>     - Create a new migration")
        print("  upgrade [revision]   - Upgrade database (default: head)")
        print("  downgrade <revision> - Downgrade database")
        print("  current              - Show current revision")
        print("  history              - Show migration history")
        print("  reset                - Reset database (drop and recreate)")
        print("  init                 - Initialize database")
        return

    command_name = sys.argv[1]

    if command_name == "create":
        if len(sys.argv) < 3:
            print("Error: Migration message required")
            return
        message = " ".join(sys.argv[2:])
        # Try offline mode first if database connection fails
        try:
            create_migration(message, offline=False)
        except Exception as e:
            print(f"Online migration failed: {e}")
            print("Trying offline mode...")
            create_migration(message, offline=True)

    elif command_name == "upgrade":
        revision = sys.argv[2] if len(sys.argv) > 2 else "head"
        upgrade_database(revision)

    elif command_name == "downgrade":
        if len(sys.argv) < 3:
            print("Error: Revision required")
            return
        revision = sys.argv[2]
        downgrade_database(revision)

    elif command_name == "current":
        show_current_revision()

    elif command_name == "history":
        show_migration_history()

    elif command_name == "reset":
        asyncio.run(reset_database())

    elif command_name == "init":
        asyncio.run(init_database())

    else:
        print(f"Unknown command: {command_name}")


if __name__ == "__main__":
    main()