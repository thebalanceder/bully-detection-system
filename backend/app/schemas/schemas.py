"""
Pydantic模型定义（API请求/响应模式）
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict
from datetime import datetime
from app.models.models import EventStatus, EventType, UserRole


# ========== 认证相关 ==========
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str
    role: UserRole
    department: Optional[str] = None
    responsible_areas: Optional[List[str]] = []


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: UserRole
    department: Optional[str] = None
    responsible_areas: Optional[List[str]] = []
    is_active: bool

    class Config:
        from_attributes = True


# ========== 事件相关 ==========
class AlertMessage(BaseModel):
    """AI服务器发送的预警消息"""
    event_id: str
    occurred_at: datetime
    location: str
    event_type: EventType
    confidence: float = Field(..., ge=0, le=1)
    video_urls: Optional[List[str]] = []
    audio_urls: Optional[List[str]] = []
    video_segments: Optional[Dict] = {}
    metadata: Optional[Dict] = {}


class EventCreate(BaseModel):
    event_id: str
    occurred_at: datetime
    location: str
    event_type: EventType
    confidence: float
    video_urls: Optional[List[str]] = []
    audio_urls: Optional[List[str]] = []
    video_segments: Optional[Dict] = {}
    metadata: Optional[Dict] = {}


class EventUpdate(BaseModel):
    status: Optional[EventStatus] = None
    priority: Optional[int] = Field(None, ge=1, le=10)
    review_result: Optional[str] = None
    review_notes: Optional[str] = None


class EventResponse(BaseModel):
    id: int
    event_id: str
    occurred_at: datetime
    location: str
    event_type: EventType
    confidence: float
    status: EventStatus
    priority: int
    video_urls: List[str]
    audio_urls: List[str]
    video_segments: Dict
    review_result: Optional[str] = None
    review_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EventReviewCreate(BaseModel):
    event_id: int
    result: str  # "确认欺凌" / "确认为嬉闹" / "误报"
    notes: Optional[str] = None
    feedback_data: Optional[Dict] = {}


# ========== 学生相关 ==========
class StudentCreate(BaseModel):
    student_id: str
    name: str
    class_name: Optional[str] = None
    grade: Optional[str] = None
    contact_info: Optional[Dict] = {}


class StudentResponse(BaseModel):
    id: int
    student_id: str
    name: str
    class_name: Optional[str] = None
    grade: Optional[str] = None

    class Config:
        from_attributes = True


class EventStudentCreate(BaseModel):
    event_id: int
    student_id: int
    role: str  # "受害者" / "施害者" / "旁观者"


# ========== 评论相关 ==========
class CommentCreate(BaseModel):
    event_id: int
    content: str


class CommentResponse(BaseModel):
    id: int
    event_id: int
    author_id: int
    author_name: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


# ========== 统计相关 ==========
class DashboardStats(BaseModel):
    total_alerts: int
    false_alarm_rate: float
    events_by_type: Dict[str, int]
    events_by_location: Dict[str, int]
    events_by_time: Dict[str, int]
    average_processing_time: float  # 小时
    pending_events: int
    resolved_events: int


# ========== 日志相关 ==========
class AuditLogResponse(BaseModel):
    id: int
    user_id: int
    username: str
    action: str
    resource_type: str
    resource_id: Optional[int] = None
    ip_address: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

