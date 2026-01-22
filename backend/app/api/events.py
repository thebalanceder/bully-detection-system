"""
事件相关API
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, or_
from typing import List, Optional
from datetime import datetime, timedelta
from app.models.database import get_db
from app.models.models import (
    Event, EventReview, EventStudent, ProcessLog,
    EventStatus, EventType, UserRole
)
from app.schemas.schemas import (
    EventCreate, EventResponse, EventUpdate,
    EventReviewCreate, AlertMessage
)
from app.security.auth import get_current_user, check_resource_access
from app.models.models import User
from app.services.audit_service import create_audit_log
from app.websocket.connection_manager import manager

router = APIRouter(prefix="/events", tags=["事件管理"])


@router.post("/alert", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def receive_alert(
    alert: AlertMessage,
    db: Session = Depends(get_db),
    api_key: str = Query(..., description="AI服务器API密钥")
):
    """接收AI服务器的预警消息（需要API密钥验证）"""
    # TODO: 验证API密钥
    # if api_key != settings.AI_SERVER_API_KEY:
    #     raise HTTPException(status_code=401, detail="无效的API密钥")
    
    # 检查事件是否已存在
    existing_event = db.query(Event).filter(Event.event_id == alert.event_id).first()
    if existing_event:
        raise HTTPException(status_code=400, detail="事件ID已存在")
    
    # 创建新事件
    new_event = Event(
        event_id=alert.event_id,
        occurred_at=alert.occurred_at,
        location=alert.location,
        event_type=alert.event_type,
        confidence=alert.confidence,
        video_urls=alert.video_urls or [],
        audio_urls=alert.audio_urls or [],
        video_segments=alert.video_segments or {},
        event_metadata=alert.metadata or {},
        status=EventStatus.PENDING,
        priority=int(alert.confidence * 10)  # 根据置信度设置优先级
    )
    
    db.add(new_event)
    db.commit()
    db.refresh(new_event)
    
    # 通过WebSocket推送预警消息
    alert_message = {
        "type": "new_alert",
        "event_id": new_event.event_id,
        "location": new_event.location,
        "event_type": new_event.event_type.value,
        "confidence": new_event.confidence,
        "occurred_at": new_event.occurred_at.isoformat(),
        "priority": new_event.priority
    }
    
    # 向负责该区域的用户推送
    # 这里简化处理，实际应根据location匹配用户的responsible_areas
    await manager.broadcast_to_all(alert_message)
    
    return new_event


@router.get("", response_model=List[EventResponse])
async def get_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[EventStatus] = None,
    event_type: Optional[EventType] = None,
    location: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取事件列表（根据用户权限过滤）"""
    query = db.query(Event)
    
    # 权限过滤：普通教师只能看到负责区域的事件
    if current_user.role not in [UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.PSYCHOLOGIST]:
        # 根据location匹配responsible_areas
        user_areas = current_user.responsible_areas or []
        if user_areas:
            # 简化：如果location包含用户负责的区域，则显示
            location_filter = or_(*[Event.location.contains(area) for area in user_areas])
            query = query.filter(location_filter)
        else:
            # 如果没有负责区域，返回空列表
            return []
    
    # 状态过滤
    if status:
        query = query.filter(Event.status == status)
    
    # 类型过滤
    if event_type:
        query = query.filter(Event.event_type == event_type)
    
    # 地点过滤
    if location:
        query = query.filter(Event.location.contains(location))
    
    # 按优先级和创建时间排序
    events = query.order_by(desc(Event.priority), desc(Event.created_at)).offset(skip).limit(limit).all()
    
    # 记录查看日志
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="查看事件列表",
        resource_type="event",
        request=None
    )
    
    return events


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取单个事件详情"""
    event = db.query(Event).filter(Event.id == event_id).first()
    
    if not event:
        raise HTTPException(status_code=404, detail="事件不存在")
    
    # 检查权限：是否可访问该区域的事件
    if not check_resource_access(current_user, [event.location]):
        raise HTTPException(status_code=403, detail="无权访问该事件")
    
    # 记录查看日志
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="查看事件详情",
        resource_type="event",
        resource_id=event_id
    )
    
    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    event_update: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新事件信息"""
    event = db.query(Event).filter(Event.id == event_id).first()
    
    if not event:
        raise HTTPException(status_code=404, detail="事件不存在")
    
    # 检查权限
    if not check_resource_access(current_user, [event.location]):
        raise HTTPException(status_code=403, detail="无权修改该事件")
    
    old_status = event.status.value if event.status else None
    
    # 更新字段
    if event_update.status is not None:
        event.status = event_update.status
    
    if event_update.priority is not None:
        event.priority = event_update.priority
    
    if event_update.review_result is not None:
        event.review_result = event_update.review_result
    
    if event_update.review_notes is not None:
        event.review_notes = event_update.review_notes
    
    event.updated_at = datetime.utcnow()
    
    # 记录状态变更日志
    if old_status != (event.status.value if event.status else None):
        process_log = ProcessLog(
            event_id=event_id,
            action="状态变更",
            old_status=old_status,
            new_status=event.status.value if event.status else None,
            operator_id=current_user.id,
            description=f"状态从 {old_status} 变更为 {event.status.value if event.status else None}"
        )
        db.add(process_log)
    
    db.commit()
    db.refresh(event)
    
    # 记录操作日志
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="更新事件",
        resource_type="event",
        resource_id=event_id
    )
    
    return event


@router.post("/{event_id}/review", response_model=dict)
async def review_event(
    event_id: int,
    review: EventReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """复核事件"""
    event = db.query(Event).filter(Event.id == event_id).first()
    
    if not event:
        raise HTTPException(status_code=404, detail="事件不存在")
    
    # 检查权限
    if not check_resource_access(current_user, [event.location]):
        raise HTTPException(status_code=403, detail="无权复核该事件")
    
    # 创建复核记录
    event_review = EventReview(
        event_id=event_id,
        reviewer_id=current_user.id,
        result=review.result,
        notes=review.notes,
        feedback_data=review.feedback_data or {}
    )
    
    # 更新事件状态
    event.reviewed_by = current_user.id
    event.reviewed_at = datetime.utcnow()
    event.review_result = review.result
    event.review_notes = review.notes
    
    if review.result == "false_positive":
        event.status = EventStatus.FALSE_ALARM
    elif review.result == "confirm_bullying":
        event.status = EventStatus.UNDER_INVESTIGATION
    
    db.add(event_review)
    db.commit()
    
    # TODO: 将反馈数据发送回AI训练集
    
    # 记录操作日志
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action=f"复核事件: {review.result}",
        resource_type="event",
        resource_id=event_id
    )
    
    return {"message": "复核成功", "review_id": event_review.id}

