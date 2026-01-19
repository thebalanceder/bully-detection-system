import torch
from ultralytics import YOLO
# 替换成您训练得到的 best.pt 两个训练出的模型的实际路径
model = YOLO(r'C:\Users\小张\data\transformer\jupyter_gpu_test\train_gpu_1768544087\weights\best.pt')
HFBDL = torch.load(r"C:\Users\小张\data\transformer\best_video_only_laptop.pth")
print(f"模型类别: {model.names}") # 应输出 {0: 'normal', 1: 'fight'}