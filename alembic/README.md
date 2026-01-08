# Database Migrations

This directory contains Alembic database migrations for the FastAPI Professional Project.

## Setup

The migration system is configured to work with async SQLAlchemy and PostgreSQL. All configuration is handled through environment variables defined in your `.env` file.

## Usage

### Using the Migration Script

The easiest way to manage migrations is through the `scripts/migrate.py` script:

```bash
# Create a new migration
python scripts/migrate.py create "Add new column to users table"

# Upgrade database to latest version
python scripts/migrate.py upgrade

# Upgrade to specific revision
python scripts/migrate.py upgrade abc123

# Downgrade to specific revision
python scripts/migrate.py downgrade abc123

# Show current revision
python scripts/migrate.py current

# Show migration history
python scripts/migrate.py history

# Reset database (drop and recreate all tables)
python scripts/migrate.py reset

# Initialize database (create all tables)
python scripts/migrate.py init
```

### Using Alembic Directly

You can also use Alembic commands directly:

```bash
# Create a new migration
alembic revision --autogenerate -m "Add new column"

# Upgrade database
alembic upgrade head

# Downgrade database
alembic downgrade -1

# Show current revision
alembic current

# Show history
alembic history
```

## Migration Files

- `env.py` - Alembic environment configuration with async support
- `script.py.mako` - Template for new migration files
- `versions/` - Directory containing all migration files
- `versions/001_initial_migration.py` - Initial migration creating users, posts, and refresh_tokens tables

## Environment Configuration

The migration system uses the following environment variables:

- `DATABASE_URL` - PostgreSQL connection URL (must use `postgresql+asyncpg://` for async support)
- `ENVIRONMENT` - Application environment (development, testing, production)

## Notes

- All migrations are designed to work with async SQLAlchemy
- The system automatically imports all models to ensure they are registered
- Migrations support both online and offline modes
- The initial migration creates all necessary tables and indexes
- Foreign key constraints are properly configured with CASCADE deletes