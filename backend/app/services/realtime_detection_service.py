"""
实时视频检测服务
集成YOLOv8学生模型和HBDFL老师模型
"""
import cv2
import os
import numpy as np
import torch
from ultralytics import YOLO
from typing import Dict, List, Optional
from datetime import datetime
import threading
import queue
import logging
from pathlib import Path
import base64

logger = logging.getLogger(__name__)


class RealtimeDetectionService:
    """实时检测服务，集成YOLOv8和HBDFL模型"""
    
    def __init__(
        self,
        yolov8_model_path: str = None,
        confidence_threshold: float = 0.5
    ):
        """
        初始化检测服务
        
        Args:
            yolov8_model_path: YOLOv8模型路径，如果为None则使用默认模型
            confidence_threshold: 置信度阈值
        """
        self.confidence_threshold = confidence_threshold
        self.is_detecting = False
        self.detection_thread: Optional[threading.Thread] = None
        self.result_queue = queue.Queue(maxsize=10)
        self.frame_buffer: List[tuple] = []  # (frame_idx, frame)
        self.buffer_size = 300  # 保存10秒的帧（假设30fps）
        self.current_frame_idx = 0
        self.fight_class_ids = set()
        
        # 加载YOLOv8模型
        try:
            # 优先使用传入的模型路径或环境变量
            env_model_path = os.environ.get("YOLOV8_MODEL_PATH") or os.environ.get("YOLO_MODEL_PATH")
            preferred_paths = [yolov8_model_path, env_model_path]
            preferred_path = next((p for p in preferred_paths if p and Path(p).exists()), None)

            if preferred_path:
                self.yolo_model = YOLO(preferred_path)
                logger.info(f"已加载YOLOv8模型: {preferred_path}")
            else:
                # 尝试使用训练好的模型路径
                trained_model_path = Path(r"C:\Users\小张\data\transformer\jupyter_gpu_test\train_gpu_1768544087\weights\best.pt")
                if trained_model_path.exists():
                    self.yolo_model = YOLO(str(trained_model_path))
                    logger.info(f"已加载训练好的YOLOv8模型: {trained_model_path}")
                    # 输出模型类别信息
                    logger.info(f"模型类别名称: {self.yolo_model.names}")
                    logger.info(f"模型类别数量: {len(self.yolo_model.names)}")
                else:
                    # 尝试使用默认模型路径
                    default_path = Path(__file__).parent.parent.parent.parent / "yolov8n.pt"
                    if default_path.exists():
                        self.yolo_model = YOLO(str(default_path))
                        logger.info(f"使用默认模型: {default_path}")
                    else:
                        self.yolo_model = YOLO('yolov8n.pt')  # 使用预训练模型
                        logger.info("使用预训练YOLOv8模型")

            if self.yolo_model is not None:
                logger.info(f"模型类别名称: {self.yolo_model.names}")
                logger.info(f"模型类别数量: {len(self.yolo_model.names)}")
                # 根据类别名称自动推断“打架/暴力”类别ID
                try:
                    name_map = self.yolo_model.names or {}
                    for cls_id, cls_name in name_map.items():
                        name_lower = str(cls_name).lower()
                        if ("fight" in name_lower) or ("violence" in name_lower) or ("violent" in name_lower):
                            self.fight_class_ids.add(int(cls_id))
                    if not self.fight_class_ids:
                        # 兜底：如果未找到，就保留默认猜测
                        self.fight_class_ids = {1}
                    logger.info(f"暴力类别ID集合: {sorted(self.fight_class_ids)}")
                except Exception as e:
                    logger.warning(f"解析暴力类别ID失败: {e}")
                    self.fight_class_ids = {1}
        except Exception as e:
            logger.error(f"加载YOLOv8模型失败: {e}")
            self.yolo_model = None
        
        # HBDFL模型可以在这里加载（如果需要）
        # self.hbdf_model = ...  # 可以后续添加
    
    def detect_frame(self, frame: np.ndarray, frame_idx: int) -> Dict:
        """对单帧进行检测"""
        if self.yolo_model is None:
            return {'boxes': [], 'scores': [], 'classes': [], 'labels': [], 'alerts': []}
        
        try:
            # OpenCV读取的图像是BGR格式，YOLOv8需要RGB格式
            # YOLOv8会自动处理BGR到RGB的转换，但为了保险起见，显式转换
            if frame is None or frame.size == 0:
                logger.warning(f"帧 {frame_idx} 为空或无效")
                return {'boxes': [], 'scores': [], 'classes': [], 'labels': [], 'alerts': []}
            
            # 确保图像格式正确（高度、宽度、通道）
            if len(frame.shape) != 3 or frame.shape[2] != 3:
                logger.warning(f"帧 {frame_idx} 格式不正确: {frame.shape}")
                return {'boxes': [], 'scores': [], 'classes': [], 'labels': [], 'alerts': []}
            
            # 使用YOLOv8进行检测（YOLOv8会自动处理BGR到RGB的转换）
            results = self.yolo_model(frame, conf=self.confidence_threshold, verbose=False)
            
            detections = {
                'boxes': [],
                'scores': [],
                'classes': [],
                'labels': [],
                'alerts': []
            }
            
            if results[0].boxes is not None and len(results[0].boxes) > 0:
                boxes = results[0].boxes.xyxy.cpu().numpy()
                scores = results[0].boxes.conf.cpu().numpy()
                classes = results[0].boxes.cls.cpu().numpy().astype(int)
                
                # 获取类别名称
                class_names = self.yolo_model.names
                
                # 首次检测时输出类别映射信息
                if not hasattr(self, '_class_names_logged'):
                    logger.info(f"模型类别映射: {class_names}")
                    logger.info(f"模型类别数量: {len(class_names)}")
                    self._class_names_logged = True
                
                # 记录检测到的类别（用于调试）
                detected_classes = set()
                
                for box, score, cls in zip(boxes, scores, classes):
                    cls_int = int(cls)
                    # 尝试多种方式获取类别名称
                    if cls_int in class_names:
                        label_name = class_names[cls_int]
                    elif str(cls_int) in class_names:
                        label_name = class_names[str(cls_int)]
                    else:
                        label_name = f'class_{cls_int}'
                    
                    detected_classes.add((cls_int, label_name))
                    
                    detections['boxes'].append(box.tolist())
                    detections['scores'].append(float(score))
                    detections['classes'].append(cls_int)
                    detections['labels'].append(label_name)
                
                # 每10帧输出一次检测信息（避免日志过多）
                if frame_idx % 10 == 0:
                    if detected_classes:
                        logger.info(f"帧 {frame_idx}: 检测到类别 {detected_classes}, 检测数量: {len(boxes)}, 分数范围: [{scores.min():.3f}, {scores.max():.3f}]")
                    else:
                        logger.debug(f"帧 {frame_idx}: 有检测结果但类别解析为空")
            else:
                # 每50帧输出一次未检测到信息
                if frame_idx % 50 == 0:
                    logger.debug(f"帧 {frame_idx}: 未检测到任何对象")
            
            # 检查是否触发暴力事件
            detected_events = self._check_violence_trigger(detections, frame_idx)
            
            # 如果检测到暴力事件，创建警报
            if detected_events:
                alerts = self._create_alerts(detections, frame_idx, detected_events)
                detections['alerts'] = alerts
            
            return detections
        except Exception as e:
            logger.error(f"检测帧时出错: {e}")
            return {'boxes': [], 'scores': [], 'classes': [], 'labels': [], 'alerts': []}
    
    def _check_violence_trigger(self, detections: Dict, frame_idx: int) -> List[str]:
        """检查是否触发暴力事件"""
        triggered_events = []
        
        # 检查是否有fight类别的检测，置信度超过阈值
        # 训练模型类别：0='normal', 1='fight'
        labels = detections.get('labels', [])
        classes = detections.get('classes', [])
        scores = detections.get('scores', [])
        
        # 每10帧输出一次详细的检测信息（用于调试）
        if frame_idx % 10 == 0 and labels:
            logger.info(f"帧 {frame_idx} 检测详情:")
            for i in range(len(labels)):
                label = labels[i]
                cls = classes[i] if i < len(classes) else -1
                score = scores[i] if i < len(scores) else 0.0
                is_fight_candidate = (cls == 1 or str(label).lower() == 'fight' or 'fight' in str(label).lower())
                meets_threshold = score >= self.confidence_threshold
                logger.info(f"  检测{i+1}: 类别={label} (ID={cls}), 置信度={score:.3f}, 阈值={self.confidence_threshold}, 是fight={is_fight_candidate}, 达到阈值={meets_threshold}")
        
        for i in range(len(labels)):
            label = labels[i]
            cls = classes[i] if i < len(classes) else -1
            score = scores[i] if i < len(scores) else 0.0
            
            # 支持多种可能的标签名称和类别ID
            # 类别1对应'fight'，类别0对应'normal'
            label_lower = str(label).lower()
            is_fight = (
                cls in self.fight_class_ids or
                label_lower == 'fight' or
                label_lower == 'fighting' or
                'fight' in label_lower or
                label_lower == 'violence' or
                label_lower == 'violent' or
                'violence' in label_lower
            )
            
            if is_fight:
                logger.info(f"帧 {frame_idx}: 发现fight类别! 类别: {label} (ID: {cls}), 置信度: {score:.3f}, 阈值: {self.confidence_threshold}")
            
            if is_fight and score >= self.confidence_threshold:
                logger.warning(f"⚠️⚠️⚠️ 帧 {frame_idx}: 检测到暴力行为! 类别: {label} (ID: {cls}), 置信度: {score:.3f}, 阈值: {self.confidence_threshold}")
                triggered_events.append('violence')
                # 避免短时间内重复触发
                if not hasattr(self, 'last_violence_frame') or frame_idx - self.last_violence_frame > 30:
                    self.last_violence_frame = frame_idx
                    break
        
        return triggered_events
    
    def _create_alerts(self, detections: Dict, frame_idx: int, events: List[str]) -> List[Dict]:
        """创建警报记录"""
        alerts = []
        for event_type in events:
            # 找到置信度最高的检测框
            max_score_idx = np.argmax(detections['scores']) if detections['scores'] else 0
            max_confidence = detections['scores'][max_score_idx] if detections['scores'] else 0.0
            
            location_box = []
            if detections.get('boxes'):
                box = detections['boxes'][max_score_idx]
                # box 可能已是 list 或 np.ndarray
                location_box = box.tolist() if hasattr(box, 'tolist') else box

            alert = {
                'id': f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{frame_idx}",
                'timestamp': datetime.now().isoformat(),
                'event_type': event_type,
                'behavior_type': 'fighting',
                'confidence': float(max_confidence),
                'frame_idx': frame_idx,
                'location': location_box
            }
            alerts.append(alert)
        return alerts
    
    def start_detection(self, source: str = "0"):
        """启动实时检测"""
        if self.is_detecting:
            logger.warning("检测已在进行中")
            return
        
        self.is_detecting = True
        self.detection_thread = threading.Thread(
            target=self._detection_loop,
            args=(source,),
            daemon=True
        )
        self.detection_thread.start()
        logger.info("实时检测已启动")
    
    def stop_detection(self):
        """停止实时检测"""
        self.is_detecting = False
        if self.detection_thread and self.detection_thread.is_alive():
            self.detection_thread.join(timeout=2)
        logger.info("实时检测已停止")
    
    def _detection_loop(self, source: str):
        """检测循环（在独立线程中运行）"""
        cap = None
        try:
            # 打开视频源
            if source.isdigit():
                camera_index = int(source)
                logger.info(f"尝试打开摄像头索引: {camera_index}")
                
                # 方法1: 尝试使用DirectShow后端（Windows推荐）
                try:
                    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
                    if cap.isOpened():
                        logger.info("使用DirectShow后端成功打开摄像头")
                    else:
                        cap.release()
                        cap = None
                except Exception as e:
                    logger.warning(f"DirectShow后端失败: {e}")
                    if cap:
                        cap.release()
                        cap = None
                
                # 方法2: 如果DirectShow失败，尝试默认后端
                if not cap or not cap.isOpened():
                    try:
                        cap = cv2.VideoCapture(camera_index, cv2.CAP_ANY)
                        if cap.isOpened():
                            logger.info("使用默认后端成功打开摄像头")
                        else:
                            cap.release()
                            cap = None
                    except Exception as e:
                        logger.warning(f"默认后端失败: {e}")
                        if cap:
                            cap.release()
                            cap = None
                
                # 方法3: 尝试其他常见索引（可能是系统识别问题）
                if not cap or not cap.isOpened():
                    logger.info("尝试其他摄像头索引...")
                    for alt_index in [1, 2, -1]:
                        if alt_index != camera_index:
                            try:
                                test_cap = cv2.VideoCapture(alt_index, cv2.CAP_DSHOW)
                                if test_cap.isOpened():
                                    # 测试是否能读取一帧
                                    ret, _ = test_cap.read()
                                    if ret:
                                        cap = test_cap
                                        logger.info(f"使用备选摄像头索引 {alt_index} 成功")
                                        break
                                    else:
                                        test_cap.release()
                            except:
                                pass
                
                # 设置摄像头参数
                if cap and cap.isOpened():
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    cap.set(cv2.CAP_PROP_FPS, 30)
                    # 尝试设置缓冲区大小（减少延迟）
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            else:
                # 视频文件
                logger.info(f"尝试打开视频文件: {source}")
                logger.info(f"原始路径字符串: {repr(source)}")
                # 标准化路径（处理Windows路径）
                import os
                # 处理可能包含转义字符的路径
                video_path = source.replace('\\', os.sep).replace('/', os.sep)
                video_path = os.path.normpath(video_path)
                logger.info(f"标准化后路径: {video_path}")
                logger.info(f"路径是否存在: {os.path.exists(video_path)}")
                
                # 如果路径不存在，尝试其他格式
                if not os.path.exists(video_path):
                    # 尝试原始路径
                    if os.path.exists(source):
                        video_path = source
                        logger.info(f"使用原始路径: {video_path}")
                    else:
                        # 尝试替换反斜杠
                        alt_path = source.replace('/', '\\')
                        if os.path.exists(alt_path):
                            video_path = alt_path
                            logger.info(f"使用替换后路径: {video_path}")
                        else:
                            logger.error(f"视频文件不存在: {video_path}")
                            logger.error(f"尝试的路径: 1) {video_path}, 2) {source}, 3) {alt_path}")
                            self.is_detecting = False
                            return
                
                # 确保路径是绝对路径
                if not os.path.isabs(video_path):
                    video_path = os.path.abspath(video_path)
                
                logger.info(f"最终使用路径: {video_path}")
                
                cap = cv2.VideoCapture(video_path)
                if not cap.isOpened():
                    logger.error(f"无法打开视频文件: {video_path}")
                    logger.error("提示：请检查文件路径是否正确，文件格式是否支持")
                    self.is_detecting = False
                    return
                
                # 获取视频信息
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                logger.info(f"视频文件打开成功: {video_path}, FPS: {fps}, 总帧数: {frame_count}")
            
            # 最终检查（仅对摄像头）
            if source.isdigit():
                if not cap or not cap.isOpened():
                    logger.error(f"无法打开视频源: {source}")
                    logger.error("提示：请确保摄像头已连接并且没有被其他程序占用")
                    self.is_detecting = False
                    return
            
            # 测试读取一帧
            ret, test_frame = cap.read()
            if not ret or test_frame is None:
                logger.error("无法从摄像头读取帧，摄像头可能被占用或已断开")
                cap.release()
                self.is_detecting = False
                return
            
            logger.info(f"成功打开并测试视频源: {source}，分辨率: {test_frame.shape}")
            
            frame_idx = 0
            while self.is_detecting:
                ret, frame = cap.read()
                if not ret:
                    logger.warning("无法读取帧，检测结束")
                    break
                
                self.current_frame_idx = frame_idx
                
                # 执行检测
                result = self.detect_frame(frame, frame_idx)
                
                # 将结果放入队列
                try:
                    self.result_queue.put_nowait({
                        'frame': frame,
                        'result': result,
                        'frame_idx': frame_idx
                    })
                except queue.Full:
                    try:
                        self.result_queue.get_nowait()
                    except queue.Empty:
                        pass
                    self.result_queue.put_nowait({
                        'frame': frame,
                        'result': result,
                        'frame_idx': frame_idx
                    })
                
                # 帧缓冲区（用于警报回放）
                self.frame_buffer.append((frame_idx, frame.copy()))
                if len(self.frame_buffer) > self.buffer_size:
                    self.frame_buffer.pop(0)
                
                frame_idx += 1
                
        except Exception as e:
            logger.error(f"检测循环出错: {e}")
        finally:
            if cap:
                cap.release()
            self.is_detecting = False
    
    def get_latest_result(self) -> Optional[Dict]:
        """获取最新的检测结果"""
        try:
            return self.result_queue.get_nowait()
        except queue.Empty:
            return None
    
    def get_replay_frames(self, start_frame: int, duration_frames: int = 150) -> List[np.ndarray]:
        """获取回放帧（5秒，假设30fps）"""
        frames = []
        for frame_idx, frame in self.frame_buffer:
            if start_frame - duration_frames <= frame_idx <= start_frame:
                frames.append(frame)
        return frames
    
    def simulate_alert(self) -> Dict:
        """模拟警报（用于演示）"""
        alert = {
            'id': f"sim_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            'timestamp': datetime.now().isoformat(),
            'event_type': 'violence',
            'behavior_type': 'fighting',
            'confidence': 0.95,
            'frame_idx': self.current_frame_idx,
            'location': [100, 100, 300, 300],
            'simulated': True
        }
        return alert
    
    def set_confidence_threshold(self, threshold: float):
        """设置置信度阈值"""
        self.confidence_threshold = max(0.0, min(1.0, threshold))
        logger.info(f"置信度阈值已更新为: {self.confidence_threshold}")
    
    def is_active(self) -> bool:
        """检查检测是否正在运行"""
        return self.is_detecting


# 全局检测服务实例
detection_service: Optional[RealtimeDetectionService] = None


def get_detection_service() -> RealtimeDetectionService:
    """获取检测服务实例（单例模式）"""
    global detection_service
    if detection_service is None:
        detection_service = RealtimeDetectionService()
    return detection_service

