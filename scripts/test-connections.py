#!/usr/bin/env python3
"""测试外部服务连接"""

import asyncio
import sys
import os
from sqlalchemy.ext.asyncio import create_async_engine
import redis.asyncio as redis

# 添加 src 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


async def test_database():
    """测试数据库连接"""
    try:
        from src.config import settings

        engine = create_async_engine(settings.DATABASE_URL)
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
            print("✅ 数据库连接成功")
        await engine.dispose()
        return True
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False


async def test_redis():
    """测试 Redis 连接"""
    try:
        from src.config import settings

        r = redis.from_url(settings.REDIS_URL)
        await r.ping()
        print("✅ Redis 连接成功")
        await r.close()
        return True
    except Exception as e:
        print(f"❌ Redis 连接失败: {e}")
        return False


async def main():
    """主测试函数"""
    print("🔍 测试外部服务连接...")

    try:
        from src.config import settings

        print(f"🐘 数据库: {settings.DATABASE_URL}")
        print(f"🔴 Redis: {settings.REDIS_URL}")
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return 1

    print()

    db_ok = await test_database()
    redis_ok = await test_redis()

    if db_ok and redis_ok:
        print("🎉 所有服务连接正常！")
        return 0
    else:
        print("💥 部分服务连接失败，请检查配置")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
