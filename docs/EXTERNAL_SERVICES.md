# 现有服务配置示例

## 环境变量配置文件

创建 `.env` 文件来配置现有服务的连接信息：

```bash
# 数据库配置 - 连接到现有 PostgreSQL
DATABASE_URL=postgresql+asyncpg://username:password@your-db-host:5432/database_name

# Redis 配置 - 连接到现有 Redis
REDIS_URL=redis://your-redis-host:6379/0

# 应用配置
API_PORT=8000
SECRET_KEY=your-secret-key-here

# 安全配置
ALLOWED_ORIGINS=["https://yourdomain.com"]
ALLOWED_HOSTS=["api.yourdomain.com"]
```

## 本地开发 - 连接本地服务

### 1. PostgreSQL 配置
```bash
# 安装并启动 PostgreSQL
brew install postgresql  # macOS
sudo apt install postgresql  # Ubuntu

# 创建数据库
createdb fastapi_dev

# 配置连接
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/fastapi_dev
```

### 2. Redis 配置
```bash
# 安装并启动 Redis
brew install redis  # macOS
sudo apt install redis-server  # Ubuntu

# 启动服务
redis-server

# 配置连接
REDIS_URL=redis://localhost:6379/0
```

### 3. Nginx 配置
创建 `/etc/nginx/sites-available/fastapi`：

```nginx
server {
    listen 80;
    server_name localhost;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/fastapi /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 服务器部署 - 连接远程服务

### 1. 服务器环境变量
创建 `/opt/fastapi-template/.env`：

```bash
# 生产数据库
DATABASE_URL=postgresql+asyncpg://db_user:db_password@db-server.example.com:5432/fastapi_prod

# Redis 服务器
REDIS_URL=redis://redis-server.example.com:6379/0

# 生产配置
ENVIRONMENT=production
API_PORT=8000
SECRET_KEY=your-production-secret-key-32-chars
LOG_LEVEL=WARNING

# 安全配置
ALLOWED_ORIGINS=["https://yourdomain.com"]
ALLOWED_HOSTS=["api.yourdomain.com"]

# 文件路径
UPLOAD_PATH=/var/www/uploads
LOG_PATH=/var/log/fastapi
```

### 2. 数据库用户和权限
```sql
-- 在 PostgreSQL 服务器上创建用户和数据库
CREATE USER db_user WITH PASSWORD 'db_password';
CREATE DATABASE fastapi_prod OWNER db_user;
GRANT ALL PRIVILEGES ON DATABASE fastapi_prod TO db_user;
```

### 3. Redis 安全配置
在 Redis 服务器上配置：
```bash
# /etc/redis/redis.conf
bind your-redis-server-ip
requirepass your-redis-password
```

### 4. Nginx 反向代理配置
创建 `/etc/nginx/sites-available/api`：

```nginx
server {
    listen 80;
    server_name api.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;
    
    ssl_certificate /path/to/ssl/cert.pem;
    ssl_certificate_key /path/to/ssl/private.key;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket 支持
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
    
    # 文件上传大小限制
    client_max_body_size 10M;
    
    # 静态文件
    location /static/ {
        alias /var/www/uploads/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

## Docker 网络 - 连接外部服务

如果使用 Docker 部署但需要连接外部服务：

### 1. 开发环境 Docker Compose
```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@host.docker.internal:5432/fastapi_dev
      - REDIS_URL=redis://host.docker.internal:6379/0
    networks:
      - app-network

networks:
  app-network:
    driver: bridge
```

### 2. 生产环境 Docker
```yaml
version: '3.8'

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile.prod
    environment:
      - DATABASE_URL=postgresql+asyncpg://db_user:db_password@db-server.example.com:5432/fastapi_prod
      - REDIS_URL=redis://redis-server.example.com:6379/0
    networks:
      - external-network
    extra_hosts:
      - "host.docker.internal:host-gateway"

networks:
  external-network:
    external: true
```

## 连接测试脚本

创建 `scripts/test-connections.py`：

```python
#!/usr/bin/env python3
"""测试外部服务连接"""

import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine
import redis.asyncio as redis

async def test_database():
    """测试数据库连接"""
    try:
        engine = create_async_engine(settings.DATABASE_URL)
        async with engine.begin() as conn:
            result = await conn.execute("SELECT 1")
            print("✅ 数据库连接成功")
        await engine.dispose()
        return True
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False

async def test_redis():
    """测试 Redis 连接"""
    try:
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
    from src.config import settings
    
    print("🔍 测试外部服务连接...")
    print(f"🐘 数据库: {settings.DATABASE_URL}")
    print(f"🔴 Redis: {settings.REDIS_URL}")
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
```

## 快速部署命令

### 本地开发
```bash
# 1. 配置环境
python scripts/setup_env.py development

# 2. 测试连接
python scripts/test-connections.py

# 3. 启动应用
./scripts/start-dev.sh
```

### 服务器部署
```bash
# 1. 配置环境
python scripts/setup_env.py production

# 2. 测试连接
python scripts/test-connections.py

# 3. 启动 Docker 容器
docker-compose -f docker-compose.prod.yml up -d

# 4. 运行迁移
docker-compose -f docker-compose.prod.yml exec api alembic upgrade head
```

## 故障排除

### 1. 数据库连接失败
```bash
# 检查数据库是否运行
pg_isready -h localhost -p 5432

# 检查用户权限
psql -h localhost -U postgres -l

# 测试连接字符串
python -c "
import sqlalchemy
engine = sqlalchemy.create_engine('postgresql://user:pass@host:5432/db')
print(engine.execute('SELECT 1').scalar())
"
```

### 2. Redis 连接失败
```bash
# 检查 Redis 是否运行
redis-cli ping

# 检查网络连接
telnet redis-host 6379

# 测试连接
python -c "
import redis
r = redis.Redis(host='redis-host', port=6379)
print(r.ping())
"
```

### 3. 网络问题
```bash
# 检查端口占用
netstat -tlnp | grep :8000

# 检查防火墙
sudo ufw status

# 测试代理配置
curl -H "Host: api.yourdomain.com" http://localhost/
```

这样配置后，你的 FastAPI 应用就可以连接到现有的数据库、Redis 和 Nginx 服务了。