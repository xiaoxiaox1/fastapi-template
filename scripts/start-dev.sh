#!/bin/bash
# FastAPI 开发启动脚本

set -e

echo "🚀 启动 FastAPI 开发环境..."

# 检查是否存在虚拟环境
if [ ! -d ".venv" ]; then
    echo "📦 创建虚拟环境..."
    python -m venv .venv
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate

# 安装依赖
echo "📚 安装依赖..."
pip install -e . || pip install -r pyproject.toml

# 检查环境配置
if [ ! -f ".env" ]; then
    echo "⚠️ 未找到 .env 文件，请先配置环境变量"
    exit 1
fi

# 运行数据库迁移
echo "🔄 运行数据库迁移..."
alembic upgrade head || echo "迁移可能已完成或无需更新"

# 启动开发服务器
echo "🌟 启动开发服务器..."
echo "📖 API 文档: http://localhost:8000/docs"
echo "🔍 ReDoc 文档: http://localhost:8000/redoc"
echo "❤️ 健康检查: http://localhost:8000/health"
echo ""

uvicorn src.main:app --reload --host 0.0.0.0 --port ${API_PORT:-8000}