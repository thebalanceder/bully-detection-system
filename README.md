# 校园欺凌预警与处理系统

## 📍 代码位置

所有代码都在：`c:\Users\小张\data\bullying_prevention_system\`

## 项目概述

本系统旨在构建一个完整的校园欺凌预警与处理平台，通过AI分析技术实时监测校园安全事件，并为教育工作者提供高效的研判、处理和管理工具。

## 系统架构

### 技术栈

**后端：**
- FastAPI (Python 3.9+)
- WebSocket (实时推送)
- SQLAlchemy (ORM)
- SQLite/PostgreSQL (数据库)
- JWT (身份认证)
- AES加密 (数据安全)

**前端：**
- React 18+
- WebSocket Client
- Ant Design
- ECharts (数据可视化)
- React Player (视频播放)

## 🚀 快速启动

### 第一步：初始化数据库

```bash
# 进入数据库目录
cd c:\Users\小张\data\bullying_prevention_system\database

# 运行初始化脚本（创建表和默认管理员）
python init_db.py
```

**默认管理员账号：**
- 用户名: `admin`
- 密码: `admin123`
- ⚠️ **请尽快修改默认密码！**

### 第二步：启动后端服务

```bash
# 进入后端目录
cd c:\Users\小张\data\bullying_prevention_system\backend

# 安装依赖（首次运行）
pip install -r requirements.txt

# 启动服务
python main.py
```

后端将在 `http://localhost:8000` 启动。

### 第三步：启动前端服务

打开**新的终端窗口**：

```bash
# 进入前端目录
cd c:\Users\小张\data\bullying_prevention_system\frontend

# 安装依赖（首次运行）
npm install

# 启动前端
npm start
```

前端将在 `http://localhost:3000` 启动，浏览器会自动打开。

### 登录系统

1. 打开浏览器访问 `http://localhost:3000`
2. 使用默认管理员账号登录：
   - 用户名: `admin`
   - 密码: `admin123`

## 📁 项目结构

```
bullying_prevention_system/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── api/               # API路由
│   │   │   ├── auth.py        # 认证接口
│   │   │   ├── events.py      # 事件管理接口
│   │   │   ├── dashboard.py   # 数据看板接口
│   │   │   ├── comments.py    # 评论接口
│   │   │   └── websocket_router.py  # WebSocket路由
│   │   ├── models/            # 数据模型
│   │   │   ├── database.py    # 数据库连接
│   │   │   └── models.py      # 数据表模型
│   │   ├── schemas/           # Pydantic模型
│   │   ├── services/          # 业务逻辑
│   │   ├── websocket/         # WebSocket处理
│   │   └── security/          # 安全相关（加密、认证）
│   ├── main.py                # 主入口文件
│   └── requirements.txt       # Python依赖
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── components/        # React组件
│   │   ├── pages/             # 页面组件
│   │   │   ├── Login.js       # 登录页
│   │   │   ├── ReviewPanel.js # 研判分析台
│   │   │   ├── EventManagement.js  # 事件管理
│   │   │   └── Dashboard.js   # 数据看板
│   │   ├── services/          # API服务
│   │   ├── context/           # React Context
│   │   └── hooks/             # 自定义Hooks
│   └── package.json           # 前端依赖
├── database/
│   └── init_db.py             # 数据库初始化脚本
├── docs/                       # 文档
│   ├── API_DOCUMENTATION.md   # API文档
│   └── DEPLOYMENT.md          # 部署文档
├── README.md                   # 本文件
└── QUICKSTART.md              # 快速启动指南
```

## 🎯 核心功能模块

### 1. 预警接收与实时推送
- WebSocket实时连接
- AI服务器预警消息接收
- 低延迟消息推送

### 2. 研判分析台 (`/review`)
- 多事件面板（按优先级排序）
- 视频/音频片段播放
- 标注反馈工具（确认欺凌/确认为嬉闹/误报）
- 反馈数据回流至AI训练集

### 3. 事件管理后台 (`/events`)
- 事件归档与查询
- 流程状态跟踪（待处理→调查中→已约谈家长→已心理介入→已闭环）
- 内部沟通留言系统

### 4. 数据看板 (`/dashboard`)
- 实时统计指标
- 事件类型分布图表
- 高频地点和时间分析

### 5. 隐私与安全
- RBAC权限控制（管理员、校领导、心理老师、班主任、普通教师）
- 数据加密存储
- 视频人脸模糊处理
- 操作审计日志

## 🔧 配置说明

### 后端环境变量（可选）

在 `backend/` 目录创建 `.env` 文件（如果不创建，将使用默认值）：

```env
DATABASE_URL=sqlite:///./bullying_prevention.db
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENCRYPTION_KEY=your-32-byte-encryption-key
```

### 前端环境变量（可选）

在 `frontend/` 目录创建 `.env` 文件：

```env
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_WS_URL=ws://localhost:8001/ws
```

## 📖 使用指南

### 测试AI预警接收

可以使用以下Python脚本测试预警接收功能：

```python
import requests
import json
from datetime import datetime

url = "http://localhost:8000/api/events/alert"
alert_data = {
    "event_id": f"TEST_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
    "occurred_at": datetime.now().isoformat(),
    "location": "教学楼3楼走廊",
    "event_type": "肢体冲突",
    "confidence": 0.85,
    "video_urls": ["http://example.com/video1.mp4"],
    "audio_urls": [],
    "video_segments": {
        "0": {"start": 0, "end": 10, "description": "前10秒"}
    },
    "metadata": {}
}

response = requests.post(url, json=alert_data, params={"api_key": "test"})
print(response.json())
```

### 访问API文档

启动后端后，访问 `http://localhost:8000/docs` 查看Swagger API文档。

## 📚 更多文档

- [快速启动指南](QUICKSTART.md) - 详细的使用说明
- [API文档](docs/API_DOCUMENTATION.md) - 完整的API接口说明
- [部署文档](docs/DEPLOYMENT.md) - 生产环境部署指南

## ⚠️ 注意事项

1. **首次运行必须先初始化数据库**（运行 `database/init_db.py`）
2. **默认管理员密码需要尽快修改**
3. **生产环境请配置强密码和加密密钥**
4. **建议使用PostgreSQL数据库**（开发环境使用SQLite）

## 🐛 常见问题

### Q: 数据库连接失败
A: 检查是否已运行 `python database/init_db.py` 初始化数据库

### Q: 前端无法连接后端
A: 确保后端已启动在 `http://localhost:8000`，检查防火墙设置

### Q: WebSocket连接失败
A: 检查WebSocket路由配置，确保token有效

### Q: 权限不足
A: 使用管理员账号登录，或检查用户角色和负责区域配置

## 📝 许可证

MIT License
