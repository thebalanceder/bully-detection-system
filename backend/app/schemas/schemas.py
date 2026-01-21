"""
Pydantic模型定义（API请求/响应模式）
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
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


# ========== 传感器相关 ==========
class SensorReport(BaseModel):
    device_id: str
    location: Optional[str] = None
    temp: Optional[float] = None
    smoke: Optional[float] = None
    sound: Optional[float] = None
    fire_risk: int = Field(0, ge=0, le=1)
    violence_risk: int = Field(0, ge=0, le=1)
    fall_risk: int = Field(0, ge=0, le=1)
    timestamp: Optional[datetime] = None


class SensorStateResponse(BaseModel):
    device_id: str
    location: str
    temp: Optional[float] = None
    smoke: Optional[float] = None
    sound: Optional[float] = None
    fire_risk: int
    violence_risk: int
    fall_risk: int
    updated_at: datetime


# ========== 多模态风险相关 ==========
class MultimodalScores(BaseModel):
    """三路模型的风险分（0~1）。缺失可不传。"""
    video_object: Optional[float] = Field(None, ge=0, le=1, description="YOLO(物品)风险分")
    video_behavior: Optional[float] = Field(None, ge=0, le=1, description="I3D(行为)风险分")
    audio: Optional[float] = Field(None, ge=0, le=1, description="VGGish(音频)风险分")


class MultimodalEvidence(BaseModel):
    """可选证据信息（用于研判/追溯）。"""
    video_urls: Optional[List[str]] = []
    audio_urls: Optional[List[str]] = []
    objects: Optional[List[str]] = Field(default_factory=list, description="风险物品标签/名称列表")
    behavior: Optional[str] = Field(None, description="行为标签/名称")
    audio_event: Optional[str] = Field(None, description="音频事件标签/名称")
    extra: Optional[Dict[str, Any]] = Field(default_factory=dict, description="其他原始输出/诊断信息")


class MultimodalRiskReport(BaseModel):
    """模型进程/终端上报多模态风险分。"""
    device_id: str
    location: Optional[str] = None
    timestamp: Optional[datetime] = None
    # 目标事件类型：允许一次上报触发多个事件（如火灾+暴力）
    event_types: List[EventType] = Field(default_factory=list, description="本次上报关联的事件类型列表；为空则由系统按启发式推断")
    scores: MultimodalScores
    evidence: Optional[MultimodalEvidence] = None
    # 是否直接落库创建事件（否则只推送risk_update用于看板/预警预热）
    create_events: bool = True


class FusionResult(BaseModel):
    event_type: EventType
    decision: str
    confidence: float = Field(..., ge=0, le=1)
    priority: int = Field(..., ge=1, le=10)
    explain: Dict[str, Any] = Field(default_factory=dict)


class MultimodalReportResponse(BaseModel):
    message: str
    device_id: str
    location: str
    timestamp: datetime
    fusion: List[FusionResult]
    created_event_ids: List[str] = Field(default_factory=list)

