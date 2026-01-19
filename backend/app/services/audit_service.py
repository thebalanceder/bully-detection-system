"""
审计日志服务
"""
from sqlalchemy.orm import Session
from app.models.models import AuditLog
from fastapi import Request
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def create_audit_log(
    db: Session,
    user_id: int,
    action: str,
    resource_type: str,
    resource_id: int = None,
    request: Request = None,
    details: dict = None
):
    """创建审计日志"""
    try:
        ip_address = None
        user_agent = None
        
        if request:
            ip_address = request.client.host if request.client else None
            user_agent = request.headers.get("user-agent")
        
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details or {}
        )
        
        db.add(audit_log)
        db.commit()
        logger.info(f"审计日志已创建: 用户{user_id} 执行了 {action} 操作")
        
    except Exception as e:
        logger.error(f"创建审计日志失败: {e}")
        db.rollback()

