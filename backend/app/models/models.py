"""
Data Models Definition
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, ForeignKey, Enum as SQLEnum, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.models.database import Base


class EventStatus(str, enum.Enum):
    """Event Status Enum"""
    PENDING = "Pending"
    UNDER_INVESTIGATION = "Under Investigation"
    PARENT_INTERVIEWED = "Parent Interviewed"
    PSYCHOLOGICAL_INTERVENTION = "Psychological Intervention"
    RESOLVED = "Resolved"
    FALSE_ALARM = "False Alarm"


class EventType(str, enum.Enum):
    """Event Type Enum"""
    FIRE = "Fire"
    FALL = "Fall"
    DANGEROUS_OBJECT = "Dangerous Object"
    PHYSICAL_CONFLICT = "Physical Conflict"
    ABNORMAL_GATHERING = "Abnormal Gathering"
    VERBAL_BULLYING = "Verbal Bullying"
    CYBER_BULLYING = "Cyber Bullying"
    ISOLATION = "Isolation"
    OTHER = "Other"


class UserRole(str, enum.Enum):
    """User Role Enum"""
    ADMIN = "Admin"
    PRINCIPAL = "Principal"
    PSYCHOLOGIST = "Psychologist"
    CLASS_TEACHER = "Class Teacher"
    TEACHER = "Teacher"
    SECURITY = "Security"


class User(Base):
    """User Table"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False)
    department = Column(String(100))  # Department/Class
    responsible_areas = Column(JSON, default=list)  # List of responsible areas
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    reviewed_events = relationship("EventReview", back_populates="reviewer")
    created_events = relationship("Event", foreign_keys="Event.created_by", back_populates="creator")
    comments = relationship("EventComment", back_populates="author")
    audit_logs = relationship("AuditLog", back_populates="user")


class Student(Base):
    """Student Table"""
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String(50), unique=True, index=True, nullable=False)  # Student ID
    name = Column(String(100), nullable=False)
    class_name = Column(String(50))  # Class
    grade = Column(String(20))  # Grade
    contact_info = Column(JSON)  # Contact Info
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    involved_events = relationship("EventStudent", back_populates="student")


class Event(Base):
    """Alert Event Table"""
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(50), unique=True, index=True, nullable=False)  # Event Unique ID
    occurred_at = Column(DateTime, nullable=False)  # Occurred At
    location = Column(String(200), nullable=False)  # Location
    event_type = Column(SQLEnum(EventType), nullable=False)  # Alert Type
    confidence = Column(Float, nullable=False)  # AI Confidence 0-1
    
    # Media Resources
    video_urls = Column(JSON, default=list)  # Video Segment URL List
    audio_urls = Column(JSON, default=list)  # Audio File Path List
    video_segments = Column(JSON, default=dict)  # Key Segments (First 10s, middle, last 10s, etc.)
    
    # Processing Status
    status = Column(SQLEnum(EventStatus), default=EventStatus.PENDING)
    priority = Column(Integer, default=5)  # Priority 1-10
    
    # Related Info
    created_by = Column(Integer, ForeignKey("users.id"))  # Creator (AI System)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)  # Reviewer
    reviewed_at = Column(DateTime, nullable=True)  # Review Time
    
    # Review Result
    review_result = Column(String(50), nullable=True)  # "Confirm Bullying" / "Confirm Playful" / "False Alarm"
    review_notes = Column(Text, nullable=True)  # Review Notes
    
    # Metadata
    event_metadata = Column(JSON, default=dict)  # Other Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_events")
    reviews = relationship("EventReview", back_populates="event")
    students = relationship("EventStudent", back_populates="event")
    process_logs = relationship("ProcessLog", back_populates="event")
    comments = relationship("EventComment", back_populates="event")


class EventStudent(Base):
    """Event-Student Association Table"""
    __tablename__ = "event_students"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    role = Column(String(50))  # "Victim" / "Perpetrator" / "Bystander"
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    event = relationship("Event", back_populates="students")
    student = relationship("Student", back_populates="involved_events")


class EventReview(Base):
    """Event Review Record Table"""
    __tablename__ = "event_reviews"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    result = Column(String(50), nullable=False)  # "Confirm Bullying" / "Confirm Playful" / "False Alarm"
    notes = Column(Text, nullable=True)
    feedback_data = Column(JSON, default=dict)  # Feedback data for AI training set
    reviewed_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    event = relationship("Event", back_populates="reviews")
    reviewer = relationship("User", back_populates="reviewed_events")


class ProcessLog(Base):
    """Process Log Table"""
    __tablename__ = "process_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    action = Column(String(100), nullable=False)  # Action Type
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=True)
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    event = relationship("Event", back_populates="process_logs")


class EventComment(Base):
    """Event Comment Table (Internal Communication)"""
    __tablename__ = "event_comments"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    event = relationship("Event", back_populates="comments")
    author = relationship("User", back_populates="comments")


class AuditLog(Base):
    """Audit Log Table (Operation Trace)"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(100), nullable=False)  # Action Type
    resource_type = Column(String(50), nullable=False)  # Resource Type (event, student, etc.)
    resource_id = Column(Integer, nullable=True)  # Resource ID
    ip_address = Column(String(50))
    user_agent = Column(String(255))
    details = Column(JSON, default=dict)  # Operation Details
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="audit_logs")

