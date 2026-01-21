"""
YOLOv8 校园安全多类目标检测训练脚本（适配本系统的“多模态→融合→事件”链路）

## 你得到什么（适合我们系统的“创新点”）
1) **单模型多风险类别**：用一个 YOLOv8 检测模型同时学：
   - 火灾相关：flame / smoke
   - 危险物品：knife / stick（可按你们数据扩展）
   - 行为近似框：fight（可标注“打架人群区域”作为检测框）
   - 跌倒：fall_person（可标注倒地人体区域）
   这样终端侧可以直接输出“物品风险分”，并且能按类别映射到系统 EventType。

2) **两阶段训练（更贴合监控场景）**：
   - Stage 1：强增强（mosaic/mixup/hsv 等）提高泛化
   - Stage 2：关闭强增强 + 提升分辨率，贴近真实监控画质，减少误报

3) **自动生成 risk_profile.json（对接你们后端）**：
   - 输出“类别 → 事件类型(EventType) → 权重/阈值”的映射文件
   - 终端推理后可据此直接生成三路分数之一（video_object_score），上报到 `/api/multimodal/report`

## 数据集要求（标准 YOLO Detection 格式）
你需要准备一个 data.yaml，指向 images/labels：

dataset/
  images/
    train/xxx.jpg
    val/yyy.jpg
  labels/
    train/xxx.txt
    val/yyy.txt
  data.yaml

data.yaml 示例（你可以直接用脚本自动生成的模板）：
  path: dataset
  train: images/train
  val: images/val
  names:
    0: flame
    1: smoke
    2: knife
    3: stick
    4: fight
    5: fall_person

## 运行示例
python backend/scripts/train_yolov8_school_safety.py ^
  --dataset_root D:\\data\\school_safety_yolo ^
  --model yolov8n.pt ^
  --epochs1 60 --epochs2 30 ^
  --imgsz1 640 --imgsz2 960 ^
  --batch 16

或直接给现成 data.yaml：
python backend/scripts/train_yolov8_school_safety.py --data D:\\data\\school_safety_yolo\\data.yaml
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from ultralytics import YOLO


DEFAULT_CLASS_NAMES: List[str] = [
    # 火灾
    "flame",
    "smoke",
    # 危险物品（可按你们实际数据扩展，比如 "gun", "scissors"）
    "knife",
    "stick",
    # 行为近似框（把“打架区域/人群框”当目标检测来训练）
    "fight",
    # 跌倒（倒地人体框）
    "fall_person",
]


@dataclass(frozen=True)
class RiskRule:
    """类别如何映射到系统事件类型（EventType 的中文值），以及默认权重/阈值。"""
    event_type: str
    weight: float = 1.0
    threshold: float = 0.35  # 推理时常用的类内阈值（可后续用校准集调整）


def default_risk_profile(class_names: List[str]) -> Dict[str, List[Dict]]:
    """
    输出到 risk_profile.json：
    - class_name -> [{event_type, weight, threshold}, ...]

    说明：
    - flame/smoke → 火灾
    - knife/stick → 危险物品
    - fight → 肢体冲突
    - fall_person → 跌倒
    """
    mapping: Dict[str, List[RiskRule]] = {}
    for name in class_names:
        if name in {"flame", "smoke"}:
            mapping[name] = [RiskRule(event_type="火灾", weight=1.0, threshold=0.30)]
        elif name in {"knife", "stick"}:
            mapping[name] = [RiskRule(event_type="危险物品", weight=0.9, threshold=0.35)]
        elif name in {"fight"}:
            mapping[name] = [RiskRule(event_type="肢体冲突", weight=1.0, threshold=0.40)]
        elif name in {"fall_person"}:
            mapping[name] = [RiskRule(event_type="跌倒", weight=1.0, threshold=0.40)]
        else:
            mapping[name] = [RiskRule(event_type="其他", weight=0.5, threshold=0.50)]

    return {k: [r.__dict__ for r in v] for k, v in mapping.items()}


def write_data_yaml(dataset_root: Path, class_names: List[str]) -> Path:
    """
    生成一个最小可用的 data.yaml（便于上手，避免手写出错）。
    Ultralytics 支持 yaml 格式很灵活，这里用最常见写法。
    """
    dataset_root = dataset_root.resolve()
    yaml_path = dataset_root / "data.yaml"
    names_lines = "\n".join([f"  {i}: {n}" for i, n in enumerate(class_names)])
    content = (
        f"path: {dataset_root.as_posix()}\n"
        f"train: images/train\n"
        f"val: images/val\n"
        f"names:\n{names_lines}\n"
    )
    yaml_path.write_text(content, encoding="utf-8")
    return yaml_path


def write_risk_profile(output_dir: Path, class_names: List[str]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    profile_path = output_dir / "risk_profile.json"
    profile = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "class_names": class_names,
        "mapping": default_risk_profile(class_names),
        "notes": (
            "用于终端推理后将 YOLO 类别置信度聚合为系统 EventType 风险分。"
            "你可以在校准集上调 threshold/weight，以控制误报/漏报。"
        ),
    }
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    return profile_path


def train_two_stage(
    data_yaml: str,
    model: str,
    project: str,
    name: str,
    device: Optional[str],
    imgsz1: int,
    imgsz2: int,
    epochs1: int,
    epochs2: int,
    batch: int,
    seed: int,
    workers: int,
):
    """
    两阶段训练：
    - Stage1：强增强，提升泛化
    - Stage2：关闭强增强+更大分辨率，贴合真实监控
    """
    yolo = YOLO(model)

    # Stage 1：强增强（注意：不同 ultralytics 版本可用参数略有差异，以下是常用且稳定的）
    yolo.train(
        data=data_yaml,
        project=project,
        name=name,
        device=device,
        imgsz=imgsz1,
        epochs=epochs1,
        batch=batch,
        seed=seed,
        workers=workers,
        # 监控摄像头常见：光照变化、压缩失真、轻微抖动
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=2.0,
        translate=0.1,
        scale=0.5,
        shear=0.0,
        perspective=0.0,
        flipud=0.0,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.15,
        copy_paste=0.0,
        close_mosaic=10,  # 最后10个epoch自动关闭mosaic，减少假纹理误报
        cache=False,
    )

    # Stage 2：贴近真实（关闭强增强、提高分辨率），用 Stage1 的 best 权重继续训练
    runs_dir = Path(project) / name
    best_ckpt = runs_dir / "weights" / "best.pt"
    if best_ckpt.exists():
        yolo = YOLO(str(best_ckpt))

    yolo.train(
        data=data_yaml,
        project=project,
        name=name,
        device=device,
        imgsz=imgsz2,
        epochs=epochs2,
        batch=batch,
        seed=seed,
        workers=workers,
        mosaic=0.0,
        mixup=0.0,
        close_mosaic=0,
        cache=False,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=str, default=None, help="data.yaml 路径（优先使用）")
    parser.add_argument("--dataset_root", type=str, default=None, help="数据集根目录（将自动生成 data.yaml）")
    parser.add_argument("--classes", type=str, default=None, help="自定义类别（逗号分隔），不传则用默认")

    parser.add_argument("--model", type=str, default="yolov8n.pt", help="初始权重（如 yolov8n.pt 或你已有 best.pt）")
    parser.add_argument("--project", type=str, default="runs/school_safety", help="训练输出目录")
    parser.add_argument("--name", type=str, default="yolov8_school_safety", help="实验名（runs/<project>/<name>）")
    parser.add_argument("--device", type=str, default=None, help="cuda:0 / cpu / None(自动)")

    parser.add_argument("--epochs1", type=int, default=60)
    parser.add_argument("--epochs2", type=int, default=30)
    parser.add_argument("--imgsz1", type=int, default=640)
    parser.add_argument("--imgsz2", type=int, default=960)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    if not args.data and not args.dataset_root:
        raise SystemExit("必须提供 --data 或 --dataset_root 之一")

    class_names = DEFAULT_CLASS_NAMES
    if args.classes:
        class_names = [c.strip() for c in args.classes.split(",") if c.strip()]
        if not class_names:
            raise SystemExit("--classes 解析为空")

    if args.data:
        data_yaml = Path(args.data).resolve()
    else:
        dataset_root = Path(args.dataset_root).resolve()
        data_yaml = write_data_yaml(dataset_root, class_names)

    project = str(Path(args.project))
    name = args.name

    # 写出风险映射文件（对接后端融合/告警）
    runs_dir = Path(project) / name
    write_risk_profile(runs_dir, class_names)

    # 写出一份元信息，方便版本追踪（也便于你们做审计/回滚）
    meta = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "model_init": args.model,
        "data_yaml": str(data_yaml),
        "classes": class_names,
        "train_plan": {
            "stage1": {"epochs": args.epochs1, "imgsz": args.imgsz1, "mosaic": 1.0, "mixup": 0.15, "close_mosaic": 10},
            "stage2": {"epochs": args.epochs2, "imgsz": args.imgsz2, "mosaic": 0.0, "mixup": 0.0},
        },
        "system_integration": {
            "recommended_output": "video_object_score (0~1)",
            "backend_endpoint": "/api/multimodal/report",
            "risk_profile": str((runs_dir / "risk_profile.json").resolve()),
            "fusion_note": "后端会把 video_object/video_behavior/audio 三路分数融合为总风险并创建事件/推送。",
        },
    }
    runs_dir.mkdir(parents=True, exist_ok=True)
    (runs_dir / "train_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    # 开始训练
    device = args.device
    if device is None:
        device = "cuda:0" if os.environ.get("CUDA_VISIBLE_DEVICES") else None

    train_two_stage(
        data_yaml=str(data_yaml),
        model=args.model,
        project=project,
        name=name,
        device=device,
        imgsz1=args.imgsz1,
        imgsz2=args.imgsz2,
        epochs1=args.epochs1,
        epochs2=args.epochs2,
        batch=args.batch,
        seed=args.seed,
        workers=args.workers,
    )

    print("[done] 训练完成。输出目录：", str((Path(project) / name).resolve()))
    print("[done] risk_profile.json：", str((Path(project) / name / "risk_profile.json").resolve()))


if __name__ == "__main__":
    main()

