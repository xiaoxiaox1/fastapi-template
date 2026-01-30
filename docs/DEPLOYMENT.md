# FastAPI 项目运行指南

## 项目结构

```
fastapi-template/
├── src/                     # 源代码目录
│   ├── main.py             # 应用入口
│   ├── config.py           # 配置管理
│   ├── database.py         # 数据库连接
│   ├── auth/               # 认证模块
│   ├── users/              # 用户模块
│   └── posts/              # 文章模块
├── config/                 # 配置文件目录
│   ├── .env.base          # 基础配置
│   └── environments/       # 环境配置
├── scripts/                # 脚本目录
├── tests/                  # 测试目录
├── storage/                # 存储目录
│   ├── logs/              # 日志文件
│   └── uploads/           # 上传文件
├── docker-compose.yml      # Docker编排文件
├── Dockerfile             # Docker镜像构建文件
├── pyproject.toml         # 项目配置和依赖
└── README.md              # 项目说明
```

## 📋 环境要求

- Python 3.9+
- PostgreSQL 12+ (本地开发可使用Docker)
- Redis 6+ (可选，用于缓存)
- Node.js 16+ (用于前端工具，可选)

## 🚀 本地开发环境运行

### 方式一：使用 uv (推荐)

```bash
# 安装 uv
pip install uv

# 克隆项目
git clone <repository-url>
cd fastapi-template

# 创建虚拟环境并安装依赖
uv venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -e .

# 设置环境
python scripts/setup_env.py development

# 运行数据库迁移
alembic upgrade head

# 启动开发服务器
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 方式二：使用 pip

```bash
# 克隆项目
git clone <repository-url>
cd fastapi-template

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -e .

# 设置环境
python scripts/setup_env.py development

# 运行数据库迁移
alembic upgrade head

# 启动开发服务器
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 方式三：使用 Docker (推荐用于开发)

```bash
# 启动所有服务（包括数据库）
docker-compose up -d

# 查看日志
docker-compose logs -f api

# 进入容器执行命令
docker-compose exec api bash

# 运行数据库迁移
docker-compose exec api alembic upgrade head
```

## 🗄️ 数据库设置

### 连接现有服务 (推荐)

项目现在支持连接到现有的数据库、Redis 和 Nginx 服务。

#### 1. 配置环境变量

```bash
# 开发环境
python scripts/setup_env.py development

# 编辑 .env 文件配置现有服务地址
DATABASE_URL=postgresql+asyncpg://user:password@your-db-host:5432/db_name
REDIS_URL=redis://your-redis-host:6379/0
```

#### 2. 测试连接

```bash
# 测试外部服务连接
python scripts/test-connections.py
```

#### 3. 启动应用

```bash
# Linux/macOS
./scripts/start-dev.sh

# Windows
scripts\start-dev.bat
```

详细的外部服务配置请参考：[外部服务配置指南](EXTERNAL_SERVICES.md)

### 快速测试连接

```bash
# 测试数据库和 Redis 连接
python scripts/test-connections.py

# 如果连接成功，启动应用
uvicorn src.main:app --reload
```

## 🔧 开发工具

### 代码质量检查

```bash
# 代码格式化
black src/ tests/

# 代码检查
ruff check src/ tests/

# 类型检查
mypy src/

# 运行所有检查（使用 pre-commit）
pre-commit run --all-files
```

### 测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=src --cov-report=html

# 运行特定测试
pytest tests/test_users.py

# 运行慢测试标记的测试
pytest -m slow
```

## 🏗️ 项目构建

### 构建生产镜像

```bash
# 构建 Docker 镜像
docker build -t fastapi-template:latest .

# 多阶段构建（优化镜像大小）
docker build -f Dockerfile.prod -t fastapi-template:prod .
```

### 创建发布包

```bash
# 构建分发包
python -m build

# 检查包
twine check dist/*
```

## 🌐 服务器部署

### 方式一：Docker Compose 部署

```bash
# 创建生产环境配置
python scripts/setup_env.py production

# 编辑 .env 文件，设置生产环境变量
# DATABASE_URL=postgresql+asyncpg://user:password@db-host:5432/db_name
# SECRET_KEY=your-production-secret-key

# 启动生产服务
docker-compose -f docker-compose.prod.yml up -d

# 运行数据库迁移
docker-compose -f docker-compose.prod.yml exec api alembic upgrade head
```

### 方式二：Kubernetes 部署

```bash
# 应用 Kubernetes 配置
kubectl apply -f k8s/

# 检查部署状态
kubectl get pods -n fastapi

# 查看服务
kubectl get services -n fastapi
```

### 方式三：传统服务器部署

```bash
# 1. 安装依赖
sudo apt update
sudo apt install python3.9 python3.9-venv postgresql-12 redis-server

# 2. 创建应用用户
sudo useradd -m -s /bin/bash fastapi
sudo su - fastapi

# 3. 克隆代码
git clone <repository-url> /opt/fastapi-template
cd /opt/fastapi-template

# 4. 创建虚拟环境
python3.9 -m venv venv
source venv/bin/activate

# 5. 安装依赖
pip install -e .

# 6. 配置环境
python scripts/setup_env.py production

# 7. 配置数据库
sudo -u postgres createdb fastapi_prod
alembic upgrade head

# 8. 安装并配置 systemd 服务
sudo cp scripts/fastapi.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable fastapi
sudo systemctl start fastapi
```

## 📝 环境配置

### 开发环境配置文件示例

```bash
# .env.development
ENVIRONMENT=development
DEBUG=true
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/fastapi_dev
SECRET_KEY=dev-secret-key-for-development-only
LOG_LEVEL=DEBUG
ALLOWED_ORIGINS=["*"]
```

### 生产环境配置文件示例

```bash
# .env.production
ENVIRONMENT=production
DEBUG=false
DATABASE_URL=postgresql+asyncpg://user:password@db.example.com:5432/fastapi_prod
SECRET_KEY=CHANGE-ME-PRODUCTION-SECRET-KEY-MUST-BE-32-CHARS
LOG_LEVEL=WARNING
ALLOWED_ORIGINS=["https://yourdomain.com"]
ALLOWED_HOSTS=["api.yourdomain.com"]
```

## 🔍 健康检查

部署后可以通过以下端点检查应用状态：

```bash
# 基本健康检查
curl http://localhost:8000/health

# 详细健康检查
curl http://localhost:8000/health/detailed

# 就绪检查
curl http://localhost:8000/health/ready

# 存活检查
curl http://localhost:8000/health/live
```

## 📊 监控和日志

### 日志配置

```bash
# 查看应用日志
tail -f storage/logs/app.log

# 查看错误日志
grep "ERROR" storage/logs/app.log

# Docker 日志
docker-compose logs -f api
```

### 性能监控

```bash
# 安装监控依赖
pip install psutil

# 性能端点
curl http://localhost:8000/metrics
```

## 🔄 CI/CD 流程

### GitHub Actions 示例

```yaml
name: Deploy
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install uv
          uv pip install -e .
      - name: Run tests
        run: pytest
      - name: Build and deploy
        run: |
          docker build -t fastapi-template:${{ github.sha }} .
          # 推送到注册表并部署
```

## 🛠️ 常见问题解决

### 1. 数据库连接问题

```bash
# 检查数据库连接
docker-compose exec db psql -U postgres -d fastapi_db -c "SELECT 1;"

# 重置数据库
docker-compose down -v
docker-compose up -d db
alembic upgrade head
```

### 2. 权限问题

```bash
# 修复文件权限
sudo chown -R $USER:$USER storage/
chmod -R 755 storage/
```

### 3. 端口占用

```bash
# 检查端口占用
lsof -i :8000

# 更改端口
export PORT=8001
uvicorn src.main:app --port $PORT
```

### 4. 依赖冲突

```bash
# 重新安装依赖
pip cache purge
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -e .
```

## 📚 API 文档

启动服务后，可以通过以下地址访问 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI Schema: http://localhost:8000/openapi.json

## 🔄 数据库迁移

```bash
# 创建迁移文件
alembic revision --autogenerate -m "描述变更"

# 应用迁移
alembic upgrade head

# 回滚迁移
alembic downgrade -1

# 查看迁移历史
alembic history

# 查看当前版本
alembic current
```

## 🚨 生产环境检查清单

- [ ] 更改默认 SECRET_KEY
- [ ] 配置生产数据库
- [ ] 设置适当的 CORS 策略
- [ ] 启用 HTTPS
- [ ] 配置日志轮转
- [ ] 设置监控和告警
- [ ] 配置备份策略
- [ ] 运行安全扫描
- [ ] 性能测试
- [ ] 灾难恢复计划

---

如有问题，请查看日志文件或联系技术支持团队。