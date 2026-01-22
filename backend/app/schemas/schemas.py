"""
Pydantic Model Definitions (API Request/Response Schemas)
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.models import EventStatus, EventType, UserRole


# ========== Authentication ==========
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


# ========== Event Related ==========
class AlertMessage(BaseModel):
    """Alert message sent by AI server"""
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
    result: str  # "Confirm Bullying" / "Confirm Playful" / "False Alarm"
    notes: Optional[str] = None
    feedback_data: Optional[Dict] = {}


# ========== Student Related ==========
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
    role: str  # "Victim" / "Perpetrator" / "Bystander"


# ========== Comment Related ==========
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


# ========== Statistics Related ==========
class DashboardStats(BaseModel):
    total_alerts: int
    false_alarm_rate: float
    events_by_type: Dict[str, int]
    events_by_location: Dict[str, int]
    events_by_time: Dict[str, int]
    average_processing_time: float  # Hours
    pending_events: int
    resolved_events: int


# ========== Log Related ==========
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


# ========== Sensor Related ==========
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


# ========== Multimodal Risk Related ==========
class MultimodalScores(BaseModel):
    """Risk scores from three-stream models (0~1). Optional if missing."""
    video_object: Optional[float] = Field(None, ge=0, le=1, description="YOLO(Object) Risk Score")
    video_behavior: Optional[float] = Field(None, ge=0, le=1, description="I3D(Behavior) Risk Score")
    audio: Optional[float] = Field(None, ge=0, le=1, description="VGGish(Audio) Risk Score")


class MultimodalEvidence(BaseModel):
    """Optional evidence info (for review/tracing)."""
    video_urls: Optional[List[str]] = []
    audio_urls: Optional[List[str]] = []
    objects: Optional[List[str]] = Field(default_factory=list, description="Risk Object Labels/Names List")
    behavior: Optional[str] = Field(None, description="Behavior Label/Name")
    audio_event: Optional[str] = Field(None, description="Audio Event Label/Name")
    extra: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Other Raw Output/Diagnostic Info")


class MultimodalRiskReport(BaseModel):
    """Multimodal risk score reported by model process/terminal."""
    device_id: str
    location: Optional[str] = None
    timestamp: Optional[datetime] = None
    # Target Event Types: Allow one report to trigger multiple events (e.g. fire + violence)
    event_types: List[EventType] = Field(default_factory=list, description="List of event types associated with this report; inferred by system if empty")
    scores: MultimodalScores
    evidence: Optional[MultimodalEvidence] = None
    # Whether to create event in DB directly (otherwise only push risk_update for dashboard/alert warmup)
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

