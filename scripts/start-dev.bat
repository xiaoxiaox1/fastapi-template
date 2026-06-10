@echo off
REM FastAPI 开发启动脚本 (Windows)

echo 🚀 启动 FastAPI 开发环境...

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
    echo ⚠️ 未找到 .env 文件，请先配置环境变量
    pause
    exit /b 1
)

REM 运行数据库迁移
echo 🔄 运行数据库迁移...
alembic upgrade head || echo 迁移可能已完成或无需更新

REM 启动开发服务器
echo 🌟 启动开发服务器...
echo 📖 API 文档: http://localhost:8000/docs
echo 🔍 ReDoc 文档: http://localhost:8000/redoc
echo ❤️ 健康检查: http://localhost:8000/health
echo.

uvicorn src.main:app --reload --host 0.0.0.0 --port 8000