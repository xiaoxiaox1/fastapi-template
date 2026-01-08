# Professional FastAPI Project

A professional FastAPI application demonstrating industry best practices including domain-driven design, async operations, comprehensive validation, and property-based testing.

## Features

- **Domain-Driven Architecture**: Clean separation of concerns with domain-based package structure
- **Async Operations**: Full async/await support for optimal performance
- **Authentication & Authorization**: JWT-based authentication with role-based access control
- **Data Validation**: Comprehensive validation using Pydantic v2
- **Database Integration**: Async SQLAlchemy 2.0 with PostgreSQL
- **Testing**: Unit tests, integration tests, and property-based testing with Hypothesis
- **Code Quality**: Pre-commit hooks, Black formatting, Ruff linting, and MyPy type checking

## Project Structure

```
src/
├── main.py                 # FastAPI app initialization
├── config.py              # Application configuration
├── database.py            # Database connection and session management
├── exceptions.py          # Global exception handlers
├── middleware.py          # Custom middleware
├── auth/                  # Authentication domain
├── users/                 # User management domain
└── posts/                 # Content management domain
```

## Setup

1. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Install pre-commit hooks:**
   ```bash
   pre-commit install
   ```

5. **Run the application:**
   ```bash
   uvicorn src.main:app --reload
   ```

## Development

- **Format code:** `black src/`
- **Lint code:** `ruff src/`
- **Type check:** `mypy src/`
- **Run tests:** `pytest`
- **Run with coverage:** `pytest --cov=src`

## API Documentation

Once the application is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Requirements

- Python 3.9+
- PostgreSQL 12+

## License

MIT License