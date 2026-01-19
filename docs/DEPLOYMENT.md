# 部署文档

## 环境要求

### 后端
- Python 3.9+
- PostgreSQL 12+ (或 SQLite 用于开发)
- Redis (可选，用于消息队列)

### 前端
- Node.js 16+
- npm 或 yarn

## 后端部署

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件：

```env
DATABASE_URL=postgresql://user:password@localhost/bullying_prevention
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENCRYPTION_KEY=your-32-byte-encryption-key
```

### 3. 初始化数据库

```bash
cd database
python init_db.py
```

### 4. 启动服务

开发模式：
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

生产模式（使用Gunicorn）：
```bash
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## 前端部署

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 配置环境变量

创建 `.env` 文件：

```env
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_WS_URL=ws://localhost:8001/ws
```

### 3. 开发模式启动

```bash
npm start
```

### 4. 生产构建

```bash
npm run build
```

构建后的文件在 `build/` 目录，可以部署到 Nginx 或其他静态文件服务器。

## Nginx 配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /path/to/frontend/build;
        try_files $uri $uri/ /index.html;
    }

    # API代理
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # WebSocket代理
    location /ws {
        proxy_pass http://localhost:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Docker 部署（可选）

### Dockerfile (后端)

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose 示例

```yaml
version: '3.8'

services:
  db:
    image: postgres:13
    environment:
      POSTGRES_DB: bullying_prevention
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://user:password@db/bullying_prevention
    depends_on:
      - db

  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    depends_on:
      - backend
```

## 安全建议

1. **生产环境配置**
   - 使用强密码和密钥
   - 启用HTTPS
   - 配置防火墙规则
   - 定期更新依赖

2. **数据备份**
   - 定期备份数据库
   - 备份媒体文件
   - 测试恢复流程

3. **监控与日志**
   - 配置日志收集
   - 监控系统资源
   - 设置告警规则

## 故障排除

### 数据库连接失败
- 检查数据库服务是否运行
- 验证连接字符串是否正确
- 检查防火墙设置

### WebSocket连接失败
- 检查WebSocket服务器是否启动
- 验证token是否有效
- 检查代理配置

### 前端无法访问API
- 检查API URL配置
- 验证CORS设置
- 检查网络连接

