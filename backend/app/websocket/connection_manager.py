"""
WebSocket连接管理器
"""
from typing import Dict, List, Set
from fastapi import WebSocket
import json
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        # 存储用户ID到WebSocket连接的映射
        self.active_connections: Dict[int, WebSocket] = {}
        # 存储用户关注的房间（如特定区域的事件）
        self.user_rooms: Dict[int, Set[str]] = {}
        # 存储房间到用户ID列表的映射
        self.room_users: Dict[str, Set[int]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        """接受新的WebSocket连接"""
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info(f"用户 {user_id} WebSocket连接已建立")

    def disconnect(self, user_id: int):
        """断开WebSocket连接"""
        if user_id in self.active_connections:
            del self.active_connections[user_id]
        # 清理房间信息
        if user_id in self.user_rooms:
            rooms = self.user_rooms[user_id].copy()
            for room in rooms:
                self.leave_room(user_id, room)
            del self.user_rooms[user_id]
        logger.info(f"用户 {user_id} WebSocket连接已断开")

    def join_room(self, user_id: int, room: str):
        """用户加入房间"""
        if user_id not in self.user_rooms:
            self.user_rooms[user_id] = set()
        self.user_rooms[user_id].add(room)
        
        if room not in self.room_users:
            self.room_users[room] = set()
        self.room_users[room].add(user_id)
        logger.info(f"用户 {user_id} 加入房间 {room}")

    def leave_room(self, user_id: int, room: str):
        """用户离开房间"""
        if user_id in self.user_rooms and room in self.user_rooms[user_id]:
            self.user_rooms[user_id].remove(room)
        
        if room in self.room_users and user_id in self.room_users[room]:
            self.room_users[room].remove(user_id)
            if not self.room_users[room]:
                del self.room_users[room]
        logger.info(f"用户 {user_id} 离开房间 {room}")

    async def send_personal_message(self, message: dict, user_id: int):
        """发送个人消息"""
        if user_id in self.active_connections:
            try:
                await self.active_connections[user_id].send_json(message)
                return True
            except Exception as e:
                logger.error(f"向用户 {user_id} 发送消息失败: {e}")
                return False
        return False

    async def broadcast_to_room(self, message: dict, room: str):
        """向房间内所有用户广播消息"""
        if room not in self.room_users:
            return
        
        disconnected_users = []
        for user_id in self.room_users[room].copy():
            success = await self.send_personal_message(message, user_id)
            if not success:
                disconnected_users.append(user_id)
        
        # 清理断开的连接
        for user_id in disconnected_users:
            self.disconnect(user_id)

    async def broadcast_to_all(self, message: dict):
        """向所有连接的客户端广播消息"""
        disconnected_users = []
        for user_id in list(self.active_connections.keys()):
            success = await self.send_personal_message(message, user_id)
            if not success:
                disconnected_users.append(user_id)
        
        # 清理断开的连接
        for user_id in disconnected_users:
            self.disconnect(user_id)

    def get_connected_users(self) -> List[int]:
        """获取所有已连接的用户ID列表"""
        return list(self.active_connections.keys())


# 全局连接管理器实例
manager = ConnectionManager()

