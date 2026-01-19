"""
评论/留言API（内部沟通）
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.models.database import get_db
from app.models.models import EventComment, Event
from app.schemas.schemas import CommentCreate, CommentResponse
from app.security.auth import get_current_user, check_resource_access
from app.models.models import User
from app.services.audit_service import create_audit_log

router = APIRouter(prefix="/comments", tags=["评论"])


@router.post("", response_model=CommentResponse)
async def create_comment(
    comment: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建评论"""
    # 验证事件存在
    event = db.query(Event).filter(Event.id == comment.event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="事件不存在")
    
    # 检查权限
    if not check_resource_access(current_user, [event.location]):
        raise HTTPException(status_code=403, detail="无权评论该事件")
    
    # 创建评论
    new_comment = EventComment(
        event_id=comment.event_id,
        author_id=current_user.id,
        content=comment.content
    )
    
    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)
    
    # 记录操作日志
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="添加评论",
        resource_type="comment",
        resource_id=new_comment.id
    )
    
    # 返回评论信息（包含作者名称）
    return CommentResponse(
        id=new_comment.id,
        event_id=new_comment.event_id,
        author_id=new_comment.author_id,
        author_name=current_user.full_name,
        content=new_comment.content,
        created_at=new_comment.created_at
    )


@router.get("/event/{event_id}", response_model=List[CommentResponse])
async def get_event_comments(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取事件的所有评论"""
    # 验证事件存在
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="事件不存在")
    
    # 检查权限
    if not check_resource_access(current_user, [event.location]):
        raise HTTPException(status_code=403, detail="无权查看该事件的评论")
    
    # 获取评论
    comments = db.query(EventComment).filter(
        EventComment.event_id == event_id
    ).order_by(EventComment.created_at).all()
    
    # 构建响应（包含作者信息）
    result = []
    for comment in comments:
        author = db.query(User).filter(User.id == comment.author_id).first()
        result.append(CommentResponse(
            id=comment.id,
            event_id=comment.event_id,
            author_id=comment.author_id,
            author_name=author.full_name if author else "未知用户",
            content=comment.content,
            created_at=comment.created_at
        ))
    
    return result

