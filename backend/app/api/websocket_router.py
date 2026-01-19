"""
WebSocket路由
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session
from app.models.database import SessionLocal
from app.models.models import User
from app.websocket.connection_manager import manager
from jose import JWTError, jwt
import os
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")


def get_current_user_from_token_ws(token: str) -> User:
    """从WebSocket token获取当前用户"""
    db = SessionLocal()
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
        user = db.query(User).filter(User.username == username).first()
        return user
    except JWTError:
        return None
    finally:
        db.close()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    """WebSocket连接端点"""
    await websocket.accept()
    
    # 验证token并获取用户
    user = get_current_user_from_token_ws(token)
    
    if not user or not user.is_active:
        await websocket.close(code=1008, reason="未授权")
        return
    
    # 建立连接
    await manager.connect(websocket, user.id)
    
    try:
        # 根据用户角色和负责区域加入相应房间
        if user.responsible_areas:
            for area in user.responsible_areas:
                manager.join_room(user.id, f"location:{area}")
        
        # 根据用户角色加入角色房间
        manager.join_room(user.id, f"role:{user.role.value}")
        
        # 发送欢迎消息
        await websocket.send_json({
            "type": "connection",
            "message": f"欢迎 {user.full_name}，连接已建立"
        })
        
        # 保持连接并接收消息
        while True:
            data = await websocket.receive_json()
            
            # 处理客户端消息
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            elif data.get("type") == "subscribe":
                # 订阅特定房间
                room = data.get("room")
                if room:
                    manager.join_room(user.id, room)
                    await websocket.send_json({
                        "type": "subscribed",
                        "room": room
                    })
            elif data.get("type") == "unsubscribe":
                # 取消订阅
                room = data.get("room")
                if room:
                    manager.leave_room(user.id, room)
                    await websocket.send_json({
                        "type": "unsubscribed",
                        "room": room
                    })
    
    except WebSocketDisconnect:
        manager.disconnect(user.id)
        logger.info(f"用户 {user.id} WebSocket连接断开")

