#!/bin/bash
# FastAPI 开发启动脚本 - 连接现有服务

set -e

echo "🚀 启动 FastAPI 开发环境（使用现有服务）..."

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
    echo "⚙️ 设置开发环境..."
    python scripts/setup_env.py development
fi

# 提示用户配置现有服务
echo ""
echo "📋 确保以下现有服务已运行："
echo "  🐘 PostgreSQL: ${DATABASE_URL:-localhost:5432}"
echo "  🔴 Redis: ${REDIS_URL:-localhost:6379}"
echo "  🌐 Nginx: 配置反向代理到 localhost:8000"
echo ""

# 等待用户确认
read -p "服务是否已配置完成？(y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "请先配置现有服务后重新运行此脚本"
    exit 1
fi

# 测试数据库连接
echo "🔍 测试数据库连接..."
python -c "
import asyncio
from src.config import settings
from sqlalchemy.ext.asyncio import create_async_engine

async def test_db():
    try:
        engine = create_async_engine(settings.DATABASE_URL)
        async with engine.begin() as conn:
            await conn.execute('SELECT 1')
        print('✅ 数据库连接成功')
        await engine.dispose()
    except Exception as e:
        print(f'❌ 数据库连接失败: {e}')
        exit(1)

asyncio.run(test_db())
" || exit 1

# 测试 Redis 连接
echo "🔍 测试 Redis 连接..."
python -c "
import asyncio
from src.config import settings
import redis.asyncio as redis

async def test_redis():
    try:
        r = redis.from_url(settings.REDIS_URL)
        await r.ping()
        print('✅ Redis 连接成功')
        await r.close()
    except Exception as e:
        print(f'❌ Redis 连接失败: {e}')
        exit(1)

asyncio.run(test_redis())
" || exit 1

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