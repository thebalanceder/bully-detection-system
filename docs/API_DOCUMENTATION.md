# API文档

## 认证接口

### POST /api/auth/login
用户登录

**请求参数:**
- `username`: 用户名
- `password`: 密码

**响应:**
```json
{
  "access_token": "token_string",
  "token_type": "bearer"
}
```

### GET /api/auth/me
获取当前用户信息

**请求头:**
```
Authorization: Bearer {token}
```

**响应:**
```json
{
  "id": 1,
  "username": "admin",
  "email": "admin@example.com",
  "full_name": "系统管理员",
  "role": "管理员"
}
```

## 事件接口

### POST /api/events/alert
接收AI服务器预警消息

**请求参数:**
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
    "0": {
      "start": 0,
      "end": 10,
      "description": "前10秒"
    }
  }
}
```

### GET /api/events
获取事件列表

**查询参数:**
- `skip`: 跳过数量（默认0）
- `limit`: 返回数量（默认20）
- `status`: 状态过滤
- `event_type`: 类型过滤
- `location`: 地点过滤

### GET /api/events/{event_id}
获取单个事件详情

### PUT /api/events/{event_id}
更新事件信息

### POST /api/events/{event_id}/review
复核事件

**请求体:**
```json
{
  "result": "确认欺凌",
  "notes": "复核备注",
  "feedback_data": {}
}
```

## 评论接口

### POST /api/comments
创建评论

**请求体:**
```json
{
  "event_id": 1,
  "content": "评论内容"
}
```

### GET /api/comments/event/{event_id}
获取事件的所有评论

## 数据看板接口

### GET /api/dashboard/stats
获取统计数据

**查询参数:**
- `days`: 统计最近N天（默认30）

**响应:**
```json
{
  "total_alerts": 100,
  "false_alarm_rate": 15.5,
  "events_by_type": {
    "肢体冲突": 50,
    "异常聚集": 30
  },
  "events_by_location": {
    "教学楼": 60,
    "操场": 40
  },
  "events_by_time": {
    "10": 5,
    "14": 8
  },
  "average_processing_time": 2.5,
  "pending_events": 20,
  "resolved_events": 80
}
```

## WebSocket接口

### WS /ws?token={token}
WebSocket连接

**消息格式:**
```json
{
  "type": "new_alert",
  "event_id": "EVENT_20240101_001",
  "location": "教学楼3楼",
  "event_type": "肢体冲突",
  "confidence": 0.85,
  "occurred_at": "2024-01-01T10:00:00",
  "priority": 8
}
```

**客户端消息:**
- `ping`: 心跳检测
- `subscribe`: 订阅房间 `{"type": "subscribe", "room": "location:教学楼"}`
- `unsubscribe`: 取消订阅

