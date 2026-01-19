# 快速启动指南

## 系统概述

校园欺凌预警与处理系统是一个完整的全栈应用，包含以下核心功能：

1. ✅ **预警接收与实时推送** - WebSocket实时接收AI服务器预警消息
2. ✅ **研判分析台** - 视频/音频播放、标注反馈、多事件面板
3. ✅ **事件管理后台** - 事件归档、流程跟踪、内部沟通
4. ✅ **数据看板与统计** - 实时统计图表和数据分析
5. ✅ **隐私与安全** - RBAC权限控制、数据加密、操作审计

## 快速启动

### 1. 后端启动

```bash
# 进入后端目录
cd backend

# 安装依赖
pip install -r requirements.txt

# 初始化数据库（创建表和默认管理员）
cd ../database
python init_db.py

# 返回后端目录
cd ../backend

# 启动服务
python main.py
# 或使用 uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**默认管理员账号：**
- 用户名: `admin`
- 密码: `admin123`
- ⚠️ 生产环境请立即修改默认密码！

### 2. 前端启动

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm start
```

前端将在 `http://localhost:3000` 启动。

## 系统功能说明

### 1. 预警接收与实时推送

**API端点：**
- `POST /api/events/alert` - AI服务器发送预警消息
- `WS /ws?token={token}` - WebSocket实时推送

**消息格式：**
```json
{
  "event_id": "EVENT_20240101_001",
  "occurred_at": "2024-01-01T10:00:00",
  "location": "教学楼3楼走廊",
  "event_type": "肢体冲突",
  "confidence": 0.85,
  "video_urls": ["http://example.com/video1.mp4"],
  "audio_urls": ["http://example.com/audio1.wav"],
  "video_segments": {
    "0": {"start": 0, "end": 10, "description": "前10秒"}
  }
}
```

### 2. 研判分析台

**功能特性：**
- 左侧事件列表按优先级排序
- 右侧显示事件详情和视频/音频片段
- 支持三种复核结果：确认欺凌、确认为嬉闹、误报
- 复核反馈自动回流至AI训练集

**访问路径：** `/review`

### 3. 事件管理后台

**功能特性：**
- 事件列表查询和筛选
- 事件状态管理（待处理→调查中→已约谈家长→已心理介入→已闭环）
- 内部协作留言系统
- 处理流程时间线

**访问路径：** `/events`

### 4. 数据看板

**统计指标：**
- 总预警数、误报率
- 待处理事件数、已闭环事件数
- 平均处理时长
- 事件类型分布（饼图）
- 高频发生地点（柱状图）
- 事件发生时间分布（折线图）

**访问路径：** `/dashboard`

### 5. 隐私与安全

**RBAC权限控制：**
- **管理员** - 全部权限
- **校领导** - 查看全部事件
- **心理老师** - 更宽权限
- **班主任/普通教师** - 仅查看负责区域

**安全特性：**
- JWT身份认证
- 数据加密存储
- 视频人脸模糊处理
- 完整的操作审计日志

## 数据库模型

### 核心表结构

1. **users** - 用户表
   - 角色：管理员、校领导、心理老师、班主任、普通教师
   - 负责区域：JSON数组

2. **events** - 事件表
   - 事件ID、时间、地点、类型
   - 媒体资源URL
   - 处理状态、优先级
   - 复核结果

3. **event_reviews** - 复核记录表
   - 复核结果和备注
   - 反馈数据（用于AI训练）

4. **process_logs** - 处理流程日志
   - 状态变更记录
   - 操作人员和时间

5. **event_comments** - 事件评论
   - 内部沟通留言

6. **audit_logs** - 审计日志
   - 所有操作记录
   - IP地址、用户代理

## API文档

启动后端后，访问 `http://localhost:8000/docs` 查看Swagger API文档。

## 环境配置

### 后端环境变量

创建 `backend/.env` 文件：

```env
DATABASE_URL=sqlite:///./bullying_prevention.db
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENCRYPTION_KEY=your-32-byte-encryption-key
```

### 前端环境变量

创建 `frontend/.env` 文件：

```env
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_WS_URL=ws://localhost:8001/ws
```

## 测试AI预警接收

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

## 常见问题

### Q: 数据库连接失败
A: 检查 `DATABASE_URL` 配置，确保数据库服务正在运行。

### Q: WebSocket连接失败
A: 检查WebSocket服务器是否启动，token是否有效。

### Q: 前端无法访问API
A: 检查 `REACT_APP_API_URL` 配置和后端CORS设置。

### Q: 权限不足
A: 检查用户角色和负责区域配置。

## 下一步

1. 配置生产环境数据库（PostgreSQL）
2. 设置HTTPS和域名
3. 配置AI服务器连接
4. 设置定时备份
5. 配置日志监控

## 技术支持

更多详细信息请查看：
- [API文档](docs/API_DOCUMENTATION.md)
- [部署文档](docs/DEPLOYMENT.md)
- [README](README.md)

