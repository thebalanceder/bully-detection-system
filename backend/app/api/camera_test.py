"""
摄像头测试工具API
用于诊断和测试摄像头连接
"""
from fastapi import APIRouter
import cv2
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/camera-test", tags=["摄像头测试"])


@router.get("/list")
async def list_cameras():
    """列出所有可用的摄像头"""
    available_cameras = []
    
    # 尝试索引0-10
    for index in range(10):
        try:
            cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    info = {
                        "index": index,
                        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                        "fps": cap.get(cv2.CAP_PROP_FPS),
                        "backend": "DirectShow",
                        "status": "可用"
                    }
                    available_cameras.append(info)
                cap.release()
        except Exception as e:
            logger.debug(f"摄像头索引 {index} 不可用: {e}")
    
    # 如果DirectShow找不到，尝试默认后端
    if not available_cameras:
        for index in range(5):
            try:
                cap = cv2.VideoCapture(index)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        info = {
                            "index": index,
                            "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                            "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                            "fps": cap.get(cv2.CAP_PROP_FPS),
                            "backend": "默认",
                            "status": "可用"
                        }
                        available_cameras.append(info)
                    cap.release()
            except Exception as e:
                logger.debug(f"摄像头索引 {index} 不可用: {e}")
    
    return {
        "message": f"找到 {len(available_cameras)} 个可用摄像头",
        "cameras": available_cameras
    }


@router.get("/test/{camera_index}")
async def test_camera(camera_index: int):
    """测试指定索引的摄像头"""
    try:
        # 尝试DirectShow
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        backend = "DirectShow"
        
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(camera_index)
            backend = "默认"
        
        if not cap.isOpened():
            return {
                "success": False,
                "message": f"无法打开摄像头索引 {camera_index}",
                "suggestions": [
                    "确保摄像头已连接",
                    "检查摄像头是否被其他程序占用",
                    "尝试其他摄像头索引",
                    "检查Windows摄像头权限设置"
                ]
            }
        
        # 读取一帧
        ret, frame = cap.read()
        if not ret or frame is None:
            cap.release()
            return {
                "success": False,
                "message": f"无法从摄像头 {camera_index} 读取帧",
                "backend": backend
            }
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        cap.release()
        
        return {
            "success": True,
            "message": f"摄像头 {camera_index} 工作正常",
            "backend": backend,
            "properties": {
                "width": width,
                "height": height,
                "fps": fps,
                "frame_shape": list(frame.shape)
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"测试摄像头时出错: {str(e)}",
            "error": str(e)
        }



