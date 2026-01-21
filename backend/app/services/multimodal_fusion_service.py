from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from app.models.models import EventType
from app.services.sensor_state_service import SensorState


@dataclass(frozen=True)
class MultimodalInput:
    """三路分数 + 传感器状态（可选）。分数范围均为 0~1。"""
    video_object: Optional[float] = None
    video_behavior: Optional[float] = None
    audio: Optional[float] = None
    sensor_state: Optional[SensorState] = None


def _clamp01(x: Optional[float]) -> Optional[float]:
    if x is None:
        return None
    try:
        v = float(x)
    except Exception:
        return None
    return max(0.0, min(1.0, v))


def _noisy_or_weighted(
    video_object: Optional[float],
    video_behavior: Optional[float],
    audio: Optional[float],
    w_obj: float,
    w_beh: float,
    w_aud: float,
) -> Tuple[float, Dict[str, Any]]:
    """
    轻量“类HFBDL”融合（可上线版本）：
    - 采用加权 Noisy-OR：fused = 1 - Π(1 - w_i * s_i)
    - 优点：单模态强信号能拉高总分，多模态叠加更强；缺失模态自然忽略。
    """
    v_obj = _clamp01(video_object)
    v_beh = _clamp01(video_behavior)
    v_aud = _clamp01(audio)

    terms = []
    contrib = {"video_object": 0.0, "video_behavior": 0.0, "audio": 0.0}

    if v_obj is not None:
        terms.append(1.0 - (w_obj * v_obj))
        contrib["video_object"] = w_obj * v_obj
    if v_beh is not None:
        terms.append(1.0 - (w_beh * v_beh))
        contrib["video_behavior"] = w_beh * v_beh
    if v_aud is not None:
        terms.append(1.0 - (w_aud * v_aud))
        contrib["audio"] = w_aud * v_aud

    if not terms:
        return 0.0, {"method": "noisy_or_weighted", "weights": {"obj": w_obj, "beh": w_beh, "aud": w_aud}, "contrib": contrib}

    prod = 1.0
    for t in terms:
        prod *= max(0.0, min(1.0, t))
    fused = 1.0 - prod

    explain = {
        "method": "noisy_or_weighted",
        "weights": {"obj": w_obj, "beh": w_beh, "aud": w_aud},
        "contrib": contrib,
    }
    return max(0.0, min(1.0, fused)), explain


def _sensor_flag_for_event(event_type: EventType, sensor_state: Optional[SensorState]) -> int:
    if not sensor_state:
        return 0
    if event_type == EventType.FIRE:
        return int(sensor_state.fire_risk or 0)
    if event_type == EventType.FALL:
        return int(sensor_state.fall_risk or 0)
    # 默认：暴力/欺凌/危险物品等，用 violence_risk
    return int(sensor_state.violence_risk or 0)


def fuse_multimodal_risk(
    event_type: EventType,
    video_object_score: Optional[float],
    video_behavior_score: Optional[float],
    audio_score: Optional[float],
    sensor_state: Optional[SensorState],
    *,
    # 这些权重/阈值可以后续迁移到配置文件或真正 HFBDL 模型
    weights: Optional[Dict[str, float]] = None,
    sensor_boost: float = 0.15,
    confirm_threshold: float = 0.70,
    suspect_threshold: float = 0.45,
) -> Dict[str, Any]:
    """
    多模态融合输出：
    - decision: confirmed / suspected / sensor_only / none
    - confidence: 0~1
    - priority: 1~10
    - explain: 权重/贡献/传感器标志等解释字段（便于研判与调参）
    """
    w = weights or {"obj": 0.35, "beh": 0.45, "aud": 0.30}

    fused, explain = _noisy_or_weighted(
        video_object_score,
        video_behavior_score,
        audio_score,
        w_obj=w.get("obj", 0.35),
        w_beh=w.get("beh", 0.45),
        w_aud=w.get("aud", 0.30),
    )

    sensor_flag = _sensor_flag_for_event(event_type, sensor_state)
    boosted = min(1.0, fused + (sensor_boost if sensor_flag else 0.0))

    if boosted >= confirm_threshold:
        decision = "confirmed"
    elif boosted >= suspect_threshold and boosted > 0:
        decision = "suspected"
    elif sensor_flag:
        decision = "sensor_only"
        boosted = max(boosted, 0.60)  # 传感器单独触发时给一个可见的基础分
    else:
        decision = "none"

    priority = max(1, min(10, int(boosted * 10) + (2 if sensor_flag else 0)))

    explain_out = {
        **explain,
        "sensor_flag": sensor_flag,
        "sensor_boost": sensor_boost if sensor_flag else 0.0,
        "fused_before_sensor": fused,
        "fused_after_sensor": boosted,
        "thresholds": {"confirm": confirm_threshold, "suspect": suspect_threshold},
    }

    return {
        "decision": decision,
        "confidence": boosted,
        "priority": priority,
        "explain": explain_out,
    }

