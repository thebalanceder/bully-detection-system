"""
实时检测API路由
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
import cv2
import numpy as np
import json
import logging
import os
from datetime import datetime
from app.models.database import get_db
from app.models.models import Event, EventType, EventStatus
from app.security.auth import get_current_user
from app.models.models import User
from app.services.realtime_detection_service import get_detection_service
from app.services.sensor_state_service import get_sensor_state_service
from app.services.fusion_service import fuse_risk
from app.websocket.connection_manager import manager
import base64

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/realtime", tags=["实时检测"])


def _normalize_video_path(source: str):
    # 尝试多种格式，最大化匹配Windows路径
    video_path = source.replace('\\', os.sep).replace('/', os.sep)
    video_path = os.path.normpath(video_path)
    alt_path = source.replace('/', '\\')
    if os.path.exists(video_path):
        return video_path, [video_path, source, alt_path]
    if os.path.exists(source):
        return source, [video_path, source, alt_path]
    if os.path.exists(alt_path):
        return alt_path, [video_path, source, alt_path]
    return None, [video_path, source, alt_path]


class StartDetectionRequest(BaseModel):
    source: str = "0"  # 摄像头索引或视频文件路径


@router.post("/start")
async def start_detection(
    request: StartDetectionRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """启动实时检测"""
    detection_service = get_detection_service()
    
    if detection_service.is_active():
        raise HTTPException(status_code=400, detail="检测已在进行中")
    
    try:
        logger.info(f"收到检测请求，source: {request.source}")
        logger.info(f"source类型: {type(request.source)}, 长度: {len(request.source)}")
        logger.info(f"source原始字符串: {repr(request.source)}")

        source = request.source
        # 如果不是摄像头索引，则按视频文件路径处理并先校验
        if not source.isdigit():
            normalized_path, tried_paths = _normalize_video_path(source)
            if not normalized_path:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"视频文件不存在或无法访问: {source}。"
                        f"尝试的路径: 1) {tried_paths[0]}, 2) {tried_paths[1]}, 3) {tried_paths[2]}。"
                        "请确认文件位于后端运行机器上，并使用绝对路径。"
                    ),
                )
            source = normalized_path
            logger.info(f"使用已验证路径: {source}")

        detection_service.start_detection(source)
        return {
            "message": "检测已启动",
            "status": "running",
            "source": source
        }
    except HTTPException:
        # 直接透传HTTPException，避免被转成500
        raise
    except Exception as e:
        logger.error(f"启动检测失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"启动检测失败: {str(e)}")


@router.post("/stop")
async def stop_detection(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """停止实时检测"""
    detection_service = get_detection_service()
    detection_service.stop_detection()
    return {
        "message": "检测已停止",
        "status": "stopped"
    }


@router.get("/status")
async def get_detection_status(
    current_user: User = Depends(get_current_user)
):
    """获取检测状态"""
    detection_service = get_detection_service()
    return {
        "is_active": detection_service.is_active(),
        "confidence_threshold": detection_service.confidence_threshold,
        "current_frame": detection_service.current_frame_idx if hasattr(detection_service, 'current_frame_idx') else 0
    }


class ThresholdRequest(BaseModel):
    threshold: float


@router.post("/threshold")
async def set_confidence_threshold(
    request: ThresholdRequest = Body(...),
    current_user: User = Depends(get_current_user)
):
    """设置置信度阈值"""
    if not 0.0 <= request.threshold <= 1.0:
        raise HTTPException(status_code=400, detail="阈值必须在0.0到1.0之间")
    
    detection_service = get_detection_service()
    detection_service.set_confidence_threshold(request.threshold)
    
    return {
        "message": "置信度阈值已更新",
        "threshold": detection_service.confidence_threshold
    }


@router.get("/frame")
async def get_latest_frame(
    current_user: User = Depends(get_current_user)
):
    """获取最新的检测帧（JSON格式，包含检测结果）"""
    detection_service = get_detection_service()
    
    if not detection_service.is_active():
        raise HTTPException(status_code=400, detail="检测未启动")
    
    result = detection_service.get_latest_result()
    
    if result is None:
        return {
            "frame": None,
            "result": None,
            "frame_idx": 0
        }
    
    # 将帧编码为base64
    frame = result['frame']
    _, buffer = cv2.imencode('.jpg', frame)
    frame_base64 = base64.b64encode(buffer).decode('utf-8')
    
    return {
        "frame": f"data:image/jpeg;base64,{frame_base64}",
        "result": result['result'],
        "frame_idx": result['frame_idx']
    }


@router.post("/simulate-alert")
async def simulate_alert(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """模拟警报（用于演示）"""
    detection_service = get_detection_service()
    alert = detection_service.simulate_alert()
    
    # 将警报上传到事件管理系统
    try:
        event_id = f"alert_{alert['id']}"
        event = Event(
            event_id=event_id,
            occurred_at=datetime.fromisoformat(alert['timestamp']),
            location="模拟检测区域",
            event_type=EventType.PHYSICAL_CONFLICT,
            confidence=alert['confidence'],
            video_urls=[],
            audio_urls=[],
            video_segments={},
            event_metadata={"simulated": True, "behavior_type": alert['behavior_type']},
            status=EventStatus.PENDING,
            priority=int(alert['confidence'] * 10),
            created_by=current_user.id
        )
        
        db.add(event)
        db.commit()
        db.refresh(event)
        
        # 通过WebSocket推送警报
        alert_message = {
            "type": "new_alert",
            "event_id": event.event_id,
            "location": event.location,
            "event_type": event.event_type.value,
            "confidence": event.confidence,
            "occurred_at": event.occurred_at.isoformat(),
            "priority": event.priority,
            "simulated": True
        }
        
        await manager.broadcast_to_all(alert_message)
        
        return {
            "message": "模拟警报已创建",
            "alert": alert,
            "event_id": event.event_id
        }
    except Exception as e:
        logger.error(f"创建模拟警报失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建模拟警报失败: {str(e)}")


@router.post("/upload-alert")
async def upload_alert(
    alert_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """上传检测到的警报到事件管理系统"""
    try:
        # 创建事件
        event_id = f"alert_{alert_data.get('id', datetime.now().strftime('%Y%m%d%H%M%S'))}"
        location_value = alert_data.get('location', [])
        if isinstance(location_value, (list, dict)):
            location_value = json.dumps(location_value, ensure_ascii=False)

        device_id = alert_data.get('device_id')
        sensor_service = get_sensor_state_service()
        sensor_state = sensor_service.get_state(device_id) if device_id else sensor_service.get_latest_state()

        fusion = fuse_risk(
            event_type=EventType.PHYSICAL_CONFLICT,
            model_confidence=alert_data.get('confidence', 0.5),
            sensor_state=sensor_state,
        )

        event = Event(
            event_id=event_id,
            occurred_at=datetime.fromisoformat(alert_data.get('timestamp', datetime.now().isoformat())),
            location=location_value if location_value else '未知区域',
            event_type=EventType.PHYSICAL_CONFLICT,
            confidence=fusion["confidence"],
            video_urls=alert_data.get('video_urls', []),
            audio_urls=alert_data.get('audio_urls', []),
            video_segments=alert_data.get('video_segments', {}),
            event_metadata={
                "behavior_type": alert_data.get('behavior_type', 'fighting'),
                "frame_idx": alert_data.get('frame_idx', 0),
                "detection_box": alert_data.get('location', []),
                "sensor": sensor_state.to_dict() if sensor_state else None,
                "fusion": fusion
            },
            status=EventStatus.PENDING,
            priority=fusion["priority"],
            created_by=current_user.id
        )
        
        db.add(event)
        db.commit()
        db.refresh(event)
        
        # 通过WebSocket推送警报
        alert_message = {
            "type": "new_alert",
            "event_id": event.event_id,
            "location": event.location,
            "event_type": event.event_type.value,
            "confidence": event.confidence,
            "occurred_at": event.occurred_at.isoformat(),
            "priority": event.priority
        }
        
        await manager.broadcast_to_all(alert_message)
        
        return {
            "message": "警报已上传",
            "event_id": event.event_id
        }
    except Exception as e:
        logger.error(f"上传警报失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"上传警报失败: {str(e)}")


@router.websocket("/ws/detection")
async def websocket_detection(websocket: WebSocket):
    """WebSocket实时推送检测结果"""
    await websocket.accept()
    
    detection_service = get_detection_service()
    last_frame_idx = -1
    
    try:
        while True:
            # 获取最新检测结果
            result = detection_service.get_latest_result()
            
            if result and result['frame_idx'] != last_frame_idx:
                # 将帧编码为base64
                frame = result['frame']
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                frame_base64 = base64.b64encode(buffer).decode('utf-8')
                
                # 发送检测结果
                await websocket.send_json({
                    "type": "detection_result",
                    "frame": f"data:image/jpeg;base64,{frame_base64}",
                    "result": result['result'],
                    "frame_idx": result['frame_idx']
                })
                
                # 如果有警报，单独发送
                if result['result'].get('alerts'):
                    for alert in result['result']['alerts']:
                        await websocket.send_json({
                            "type": "alert",
                            "alert": alert
                        })
                
                last_frame_idx = result['frame_idx']
            
            # 等待一小段时间再检查
            import asyncio
            await asyncio.sleep(0.033)  # 约30fps
            
    except WebSocketDisconnect:
        logger.info("WebSocket检测连接断开")
    except Exception as e:
        logger.error(f"WebSocket检测错误: {e}")

