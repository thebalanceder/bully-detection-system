"""
数据看板API
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import datetime, timedelta
from app.models.database import get_db
from app.models.models import Event, EventReview, EventStatus, UserRole
from app.schemas.schemas import DashboardStats
from app.security.auth import get_current_user
from app.models.models import User

router = APIRouter(prefix="/dashboard", tags=["数据看板"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    days: int = 30,  # 统计最近N天
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取数据看板统计信息"""
    # 时间范围
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # 基础查询
    query = db.query(Event).filter(Event.created_at >= start_date)
    
    # 权限过滤：普通教师只能看到负责区域的数据
    if current_user.role not in [UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.PSYCHOLOGIST]:
        user_areas = current_user.responsible_areas or []
        if user_areas:
            from sqlalchemy import or_
            location_filter = or_(*[Event.location.contains(area) for area in user_areas])
            query = query.filter(location_filter)
        else:
            # 如果没有负责区域，返回空统计
            return DashboardStats(
                total_alerts=0,
                false_alarm_rate=0.0,
                events_by_type={},
                events_by_location={},
                events_by_time={},
                average_processing_time=0.0,
                pending_events=0,
                resolved_events=0
            )
    
    # 总预警数
    total_alerts = query.count()
    
    # 误报率
    false_alarms = query.filter(Event.status == EventStatus.FALSE_ALARM).count()
    false_alarm_rate = (false_alarms / total_alerts * 100) if total_alerts > 0 else 0.0
    
    # 按类型统计
    events_by_type = {}
    type_counts = query.with_entities(
        Event.event_type, func.count(Event.id)
    ).group_by(Event.event_type).all()
    for event_type, count in type_counts:
        events_by_type[event_type.value] = count
    
    # 按地点统计
    events_by_location = {}
    location_counts = query.with_entities(
        Event.location, func.count(Event.id)
    ).group_by(Event.location).limit(10).all()
    for location, count in location_counts:
        events_by_location[location] = count
    
    # 按时间统计（按小时）
    events_by_time = {}
    time_counts = query.with_entities(
        extract('hour', Event.occurred_at).label('hour'),
        func.count(Event.id)
    ).group_by('hour').all()
    for hour, count in time_counts:
        events_by_time[str(int(hour))] = count
    
    # 平均处理时长
    resolved_events = query.filter(
        Event.status.in_([EventStatus.RESOLVED, EventStatus.FALSE_ALARM])
    ).filter(Event.reviewed_at.isnot(None)).all()
    
    processing_times = []
    for event in resolved_events:
        if event.reviewed_at and event.created_at:
            delta = event.reviewed_at - event.created_at
            processing_times.append(delta.total_seconds() / 3600)  # 转换为小时
    
    average_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0.0
    
    # 待处理事件数
    pending_events = query.filter(Event.status == EventStatus.PENDING).count()
    
    # 已闭环事件数
    resolved_events_count = query.filter(
        Event.status.in_([EventStatus.RESOLVED, EventStatus.FALSE_ALARM])
    ).count()
    
    return DashboardStats(
        total_alerts=total_alerts,
        false_alarm_rate=false_alarm_rate,
        events_by_type=events_by_type,
        events_by_location=events_by_location,
        events_by_time=events_by_time,
        average_processing_time=average_processing_time,
        pending_events=pending_events,
        resolved_events=resolved_events_count
    )

