"""
Train a video violence classifier by sampling frames from labeled video folders.

Expected dataset structure:
  UBI_FIGHTS/
    fight/        *.mp4
    normal/       *.mp4
    nonfight/     *.mp4
    ... (each subfolder is a class)

Example:
  python3 train_ubi_fights_classifier.py --data_dir /mnt/d/data/bullying/UBI_FIGHTS \
    --output_dir /mnt/d/data/bullying/models/ubi_fights_cls
"""
import argparse
import json
import os
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader, random_split
from torchvision import models, transforms


VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv"}


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def scan_dataset(data_dir: Path):
    class_dirs = [p for p in data_dir.iterdir() if p.is_dir()]
    if not class_dirs:
        raise ValueError(f"No class folders found under: {data_dir}")

    label_names = [p.name for p in sorted(class_dirs)]
    label_to_idx = {name: idx for idx, name in enumerate(label_names)}
    video_items = []

    for class_dir in class_dirs:
        label = label_to_idx[class_dir.name]
        videos = [p for p in class_dir.rglob("*") if p.suffix.lower() in VIDEO_EXTS]
        if not videos:
            print(f"[warn] No videos under: {class_dir}")
            continue
        for video_path in videos:
            video_items.append((video_path, label))

    if not video_items:
        raise ValueError(f"No video files found under: {data_dir}")

    return video_items, label_names


class VideoFrameDataset(Dataset):
    def __init__(self, video_items, frame_stride: int, max_frames_per_video: int, transform=None):
        self.transform = transform
        self.samples = []

        for video_path, label in video_items:
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                print(f"[warn] Cannot open video: {video_path}")
                continue
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
            cap.release()
            if frame_count <= 0:
                print(f"[warn] No frames in video: {video_path}")
                continue

            indices = list(range(0, frame_count, frame_stride))
            if max_frames_per_video > 0 and len(indices) > max_frames_per_video:
                indices = random.sample(indices, max_frames_per_video)

            for idx in indices:
                self.samples.append((video_path, label, idx))

        if not self.samples:
            raise ValueError("No frame samples available. Check dataset and frame_stride.")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        video_path, label, frame_idx = self.samples[idx]
        cap = cv2.VideoCapture(str(video_path))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        cap.release()

        if not ret or frame is None:
            # fallback to a black frame to keep training running
            frame = np.zeros((224, 224, 3), dtype=np.uint8)

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame)
        if self.transform:
            img = self.transform(img)
        return img, label


def build_model(num_classes: int):
    model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model


def train_one_epoch(model, loader, optimizer, device):
    model.train()
    total_loss = 0.0
    correct = 0
    total = 0
    criterion = nn.CrossEntropyLoss()

    for images, labels in loader:
        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        total_loss += loss.item() * images.size(0)
        preds = outputs.argmax(dim=1)
        correct += (preds == labels).sum().item()
        total += labels.size(0)

    return total_loss / total, correct / max(total, 1)


@torch.no_grad()
def eval_one_epoch(model, loader, device):
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    criterion = nn.CrossEntropyLoss()

    for images, labels in loader:
        images = images.to(device)
        labels = labels.to(device)

        outputs = model(images)
        loss = criterion(outputs, labels)

        total_loss += loss.item() * images.size(0)
        preds = outputs.argmax(dim=1)
        correct += (preds == labels).sum().item()
        total += labels.size(0)

    return total_loss / total, correct / max(total, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, required=True)
    parser.add_argument("--output_dir", type=str, required=True)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--img_size", type=int, default=224)
    parser.add_argument("--frame_stride", type=int, default=10)
    parser.add_argument("--max_frames_per_video", type=int, default=120)
    parser.add_argument("--val_split", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--num_workers", type=int, default=2)
    args = parser.parse_args()

    set_seed(args.seed)
    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    video_items, label_names = scan_dataset(data_dir)
    print(f"[info] classes: {label_names}")
    print(f"[info] videos: {len(video_items)}")

    transform = transforms.Compose([
        transforms.Resize((args.img_size, args.img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225]),
    ])

    dataset = VideoFrameDataset(
        video_items,
        frame_stride=args.frame_stride,
        max_frames_per_video=args.max_frames_per_video,
        transform=transform,
    )

    val_size = int(len(dataset) * args.val_split)
    train_size = len(dataset) - val_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=args.num_workers)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = build_model(num_classes=len(label_names)).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    best_acc = 0.0
    for epoch in range(1, args.epochs + 1):
        train_loss, train_acc = train_one_epoch(model, train_loader, optimizer, device)
        val_loss, val_acc = eval_one_epoch(model, val_loader, device)
        print(f"[epoch {epoch}] train_loss={train_loss:.4f} train_acc={train_acc:.4f} "
              f"val_loss={val_loss:.4f} val_acc={val_acc:.4f}")

        if val_acc > best_acc:
            best_acc = val_acc
            torch.save(model.state_dict(), output_dir / "best.pt")

    with open(output_dir / "labels.json", "w", encoding="utf-8") as f:
        json.dump({"labels": label_names}, f, ensure_ascii=False, indent=2)

    print(f"[done] best_acc={best_acc:.4f}")
    print(f"[done] model saved to: {output_dir / 'best.pt'}")


if __name__ == "__main__":
    main()
