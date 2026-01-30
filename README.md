# Professional FastAPI Project

A professional FastAPI application demonstrating industry best practices including domain-driven design, async operations, comprehensive validation, and property-based testing.

## ✨ Features

- **Domain-Driven Architecture**: Clean separation of concerns with domain-based package structure
- **Async Operations**: Full async/await support for optimal performance
- **Authentication & Authorization**: JWT-based authentication with role-based access control
- **Data Validation**: Comprehensive validation using Pydantic v2
- **Database Integration**: Async SQLAlchemy 2.0 with PostgreSQL
- **Testing**: Unit tests, integration tests, and property-based testing with Hypothesis
- **Code Quality**: Pre-commit hooks, Black formatting, Ruff linting, and MyPy type checking
- **Docker Support**: Multi-environment Docker configurations
- **Production Ready**: Includes monitoring, logging, and deployment configurations

## 📁 Project Structure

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
├── docs/                   # 文档目录
├── docker-compose.yml      # Docker 开发环境
├── docker-compose.prod.yml  # Docker 生产环境
├── Dockerfile             # Docker 镜像
└── pyproject.toml         # 项目配置和依赖
```

## 🚀 快速开始

### 一键启动 (推荐)

**Linux/macOS:**
```bash
chmod +x scripts/start-dev.sh
./scripts/start-dev.sh
```

**Windows:**
```cmd
scripts\start-dev.bat
```

### 手动启动

1. **创建虚拟环境:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```

2. **安装依赖:**
   ```bash
   pip install -e .
   ```

3. **设置环境:**
   ```bash
   python scripts/setup_env.py development
   ```

4. **启动数据库 (Docker):**
   ```bash
   docker-compose up -d db redis
   ```

5. **运行数据库迁移:**
   ```bash
   alembic upgrade head
   ```

6. **启动应用:**
   ```bash
   uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
   ```

## 🐳 Docker 运行

### 开发环境
```bash
docker-compose up -d
```

### 生产环境
```bash
# 设置生产环境
python scripts/setup_env.py production

# 启动生产服务
docker-compose -f docker-compose.prod.yml up -d

# 运行迁移
docker-compose -f docker-compose.prod.yml exec api alembic upgrade head
```

## 🛠️ 开发工具

- **代码格式化:** `black src/ tests/`
- **代码检查:** `ruff check src/ tests/`
- **类型检查:** `mypy src/`
- **运行测试:** `pytest`
- **测试覆盖率:** `pytest --cov=src --cov-report=html`
- **Pre-commit 钩子:** `pre-commit run --all-files`

## 📖 文档

- [详细部署指南](docs/DEPLOYMENT.md) - 本地开发、构建和服务器部署的完整说明
- API 文档 (启动后访问):
  - Swagger UI: http://localhost:8000/docs
  - ReDoc: http://localhost:8000/redoc
  - OpenAPI Schema: http://localhost:8000/openapi.json

## 🔍 健康检查

应用启动后，可以通过以下端点检查状态：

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

## 📊 环境配置

项目支持多环境配置：

- **development** - 开发环境（默认）
- **testing** - 测试环境
- **staging** - 预发布环境
- **production** - 生产环境

使用脚本切换环境：
```bash
python scripts/setup_env.py production
```

## 🧪 测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_users.py

# 运行带标记的测试
pytest -m "unit"          # 单元测试
pytest -m "integration"    # 集成测试
pytest -m "slow"           # 慢测试

# 生成覆盖率报告
pytest --cov=src --cov-report=html
```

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
```

## 📋 环境要求

- Python 3.9+
- PostgreSQL 12+ (本地开发可使用 Docker)
- Redis 6+ (可选，用于缓存)
- Docker & Docker Compose (推荐)

## 🚨 生产部署检查清单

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

## 🤝 贡献

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🆘 支持

如有问题，请：
1. 查看 [部署文档](docs/DEPLOYMENT.md)
2. 检查 Issues 页面
3. 创建新的 Issue