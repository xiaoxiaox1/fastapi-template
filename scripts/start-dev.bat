@echo off
REM FastAPI 开发启动脚本 (Windows) - 连接现有服务

echo 🚀 启动 FastAPI 开发环境（使用现有服务）...

REM 检查是否存在虚拟环境
if not exist ".venv" (
    echo 📦 创建虚拟环境...
    python -m venv .venv
)

REM 激活虚拟环境
echo 🔧 激活虚拟环境...
call .venv\Scripts\activate

REM 安装依赖
echo 📚 安装依赖...
pip install -e . || pip install -r pyproject.toml

REM 检查环境配置
if not exist ".env" (
    echo ⚙️ 设置开发环境...
    python scripts\setup_env.py development
)

REM 提示用户配置现有服务
echo.
echo 📋 确保以下现有服务已运行：
echo   🐘 PostgreSQL: %DATABASE_URL%
echo   🔴 Redis: %REDIS_URL%
echo   🌐 Nginx: 配置反向代理到 localhost:8000
echo.

REM 等待用户确认
set /p confirm="服务是否已配置完成？(y/n): "
if /i not "%confirm%"=="y" (
    echo 请先配置现有服务后重新运行此脚本
    pause
    exit /b 1
)

REM 测试数据库连接
echo 🔍 测试数据库连接...
python -c "import asyncio; from src.config import settings; from sqlalchemy.ext.asyncio import create_async_engine; asyncio.run(create_async_engine(settings.DATABASE_URL).execute('SELECT 1'))" || (
    echo ❌ 数据库连接失败
    pause
    exit /b 1
)
echo ✅ 数据库连接成功

REM 测试 Redis 连接
echo 🔍 测试 Redis 连接...
python -c "import asyncio; from src.config import settings; import redis.asyncio as redis; asyncio.run(redis.from_url(settings.REDIS_URL).ping())" || (
    echo ❌ Redis 连接失败
    pause
    exit /b 1
)
echo ✅ Redis 连接成功

REM 运行数据库迁移
echo 🔄 运行数据库迁移...
alembic upgrade head || echo 迁移可能已完成或无需更新

REM 启动开发服务器
echo 🌟 启动开发服务器...
echo 📖 API 文档: http://localhost:8000/docs
echo 🔍 ReDoc 文档: http://localhost:8000/redoc
echo ❤️ 健康检查: http://localhost:8000/health
echo.

uvicorn src.main:app --reload --host 0.0.0.0 --port %API_PORT%