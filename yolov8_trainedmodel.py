import torch
from ultralytics import YOLO
# Replace with the actual paths of the two trained best.pt models you obtained
model = YOLO(r'C:\Users\USER-PC\Downloads\bullying_prevention_system\backend\yolov8n.pt')
HFBDL = torch.load(r"C:\Users\USER-PC\Downloads\bullying_prevention_system\backend\yolov8n.pt")
print(f"Model classes: {model.names}") # Should output {0: 'normal', 1: 'fight'}