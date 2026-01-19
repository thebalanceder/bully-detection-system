"""
测试YOLOv8模型检测功能
用于验证模型是否能正确检测
"""
import cv2
import numpy as np
from pathlib import Path
from ultralytics import YOLO

# 加载模型
model_path = r"C:\Users\小张\data\transformer\jupyter_gpu_test\train_gpu_1768544087\weights\best.pt"
print(f"加载模型: {model_path}")

model = YOLO(model_path)
print(f"模型类别: {model.names}")
print(f"类别数量: {len(model.names)}")

# 测试视频文件
video_path = r"D:\data\test.mp4"
print(f"\n测试视频: {video_path}")

cap = cv2.VideoCapture(video_path)
if not cap.isOpened():
    print("无法打开视频文件!")
    exit(1)

print(f"视频FPS: {cap.get(cv2.CAP_PROP_FPS)}")
print(f"视频总帧数: {int(cap.get(cv2.CAP_PROP_FRAME_COUNT))}")

# 读取并检测前10帧
frame_count = 0
detection_count = 0

while frame_count < 10:
    ret, frame = cap.read()
    if not ret:
        break
    
    # 使用模型检测
    results = model(frame, conf=0.5, verbose=False)
    
    if results[0].boxes is not None and len(results[0].boxes) > 0:
        boxes = results[0].boxes.xyxy.cpu().numpy()
        scores = results[0].boxes.conf.cpu().numpy()
        classes = results[0].boxes.cls.cpu().numpy().astype(int)
        
        print(f"\n帧 {frame_count}:")
        print(f"  检测数量: {len(boxes)}")
        
        for i, (box, score, cls) in enumerate(zip(boxes, scores, classes)):
            cls_int = int(cls)
            label = model.names.get(cls_int, f'class_{cls_int}')
            print(f"  检测{i+1}: 类别={cls_int}({label}), 置信度={score:.3f}, 边界框={box}")
            
            if cls_int == 1 or 'fight' in label.lower():
                print(f"    *** 检测到暴力行为! ***")
                detection_count += 1
    else:
        print(f"帧 {frame_count}: 未检测到任何对象")
    
    frame_count += 1

cap.release()

print(f"\n总结:")
print(f"  总帧数: {frame_count}")
print(f"  检测到暴力的帧数: {detection_count}")
print(f"  检测率: {detection_count/frame_count*100:.1f}%")



