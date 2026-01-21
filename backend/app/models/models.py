"""
数据模型定义
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, ForeignKey, Enum as SQLEnum, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.models.database import Base


class EventStatus(str, enum.Enum):
    """事件状态枚举"""
    PENDING = "待处理"
    UNDER_INVESTIGATION = "调查中"
    PARENT_INTERVIEWED = "已约谈家长"
    PSYCHOLOGICAL_INTERVENTION = "已心理介入"
    RESOLVED = "已闭环"
    FALSE_ALARM = "误报"


class EventType(str, enum.Enum):
    """预警类型枚举"""
    FIRE = "火灾"
    FALL = "跌倒"
    DANGEROUS_OBJECT = "危险物品"
    PHYSICAL_CONFLICT = "肢体冲突"
    ABNORMAL_GATHERING = "异常聚集"
    VERBAL_BULLYING = "言语欺凌"
    CYBER_BULLYING = "网络欺凌"
    ISOLATION = "孤立排挤"
    OTHER = "其他"


class UserRole(str, enum.Enum):
    """用户角色枚举"""
    ADMIN = "管理员"
    PRINCIPAL = "校领导"
    PSYCHOLOGIST = "心理老师"
    CLASS_TEACHER = "班主任"
    TEACHER = "普通教师"
    SECURITY = "安保人员"


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False)
    department = Column(String(100))  # 所属部门/班级
    responsible_areas = Column(JSON, default=list)  # 负责区域列表
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    reviewed_events = relationship("EventReview", back_populates="reviewer")
    created_events = relationship("Event", foreign_keys="Event.created_by", back_populates="creator")
    comments = relationship("EventComment", back_populates="author")
    audit_logs = relationship("AuditLog", back_populates="user")


class Student(Base):
    """学生表"""
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String(50), unique=True, index=True, nullable=False)  # 学号
    name = Column(String(100), nullable=False)
    class_name = Column(String(50))  # 班级
    grade = Column(String(20))  # 年级
    contact_info = Column(JSON)  # 联系方式
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    involved_events = relationship("EventStudent", back_populates="student")


class Event(Base):
    """预警事件表"""
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(50), unique=True, index=True, nullable=False)  # 事件唯一ID
    occurred_at = Column(DateTime, nullable=False)  # 发生时间
    location = Column(String(200), nullable=False)  # 发生地点
    event_type = Column(SQLEnum(EventType), nullable=False)  # 预警类型
    confidence = Column(Float, nullable=False)  # AI置信度 0-1
    
    # 媒体资源
    video_urls = Column(JSON, default=list)  # 视频片段URL列表
    audio_urls = Column(JSON, default=list)  # 音频文件路径列表
    video_segments = Column(JSON, default=dict)  # 关键片段（前10秒、中段、后10秒等）
    
    # 处理状态
    status = Column(SQLEnum(EventStatus), default=EventStatus.PENDING)
    priority = Column(Integer, default=5)  # 优先级 1-10
    
    # 关联信息
    created_by = Column(Integer, ForeignKey("users.id"))  # 创建者（AI系统）
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)  # 复核者
    reviewed_at = Column(DateTime, nullable=True)  # 复核时间
    
    # 复核结果
    review_result = Column(String(50), nullable=True)  # "确认欺凌" / "确认为嬉闹" / "误报"
    review_notes = Column(Text, nullable=True)  # 复核备注
    
    # 元数据
    event_metadata = Column(JSON, default=dict)  # 其他元数据
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_events")
    reviews = relationship("EventReview", back_populates="event")
    students = relationship("EventStudent", back_populates="event")
    process_logs = relationship("ProcessLog", back_populates="event")
    comments = relationship("EventComment", back_populates="event")


class EventStudent(Base):
    """事件-学生关联表"""
    __tablename__ = "event_students"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    role = Column(String(50))  # "受害者" / "施害者" / "旁观者"
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    event = relationship("Event", back_populates="students")
    student = relationship("Student", back_populates="involved_events")


class EventReview(Base):
    """事件复核记录表"""
    __tablename__ = "event_reviews"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    result = Column(String(50), nullable=False)  # "确认欺凌" / "确认为嬉闹" / "误报"
    notes = Column(Text, nullable=True)
    feedback_data = Column(JSON, default=dict)  # 反馈给AI训练集的数据
    reviewed_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    event = relationship("Event", back_populates="reviews")
    reviewer = relationship("User", back_populates="reviewed_events")


class ProcessLog(Base):
    """处理流程日志表"""
    __tablename__ = "process_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    action = Column(String(100), nullable=False)  # 操作类型
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=True)
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    event = relationship("Event", back_populates="process_logs")


class EventComment(Base):
    """事件评论/留言表（内部沟通）"""
    __tablename__ = "event_comments"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    event = relationship("Event", back_populates="comments")
    author = relationship("User", back_populates="comments")


class AuditLog(Base):
    """审计日志表（操作追溯）"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(100), nullable=False)  # 操作类型
    resource_type = Column(String(50), nullable=False)  # 资源类型（event, student等）
    resource_id = Column(Integer, nullable=True)  # 资源ID
    ip_address = Column(String(50))
    user_agent = Column(String(255))
    details = Column(JSON, default=dict)  # 操作详情
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    user = relationship("User", back_populates="audit_logs")

