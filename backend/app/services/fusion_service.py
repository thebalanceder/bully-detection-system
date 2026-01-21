from typing import Dict, Optional

from app.models.models import EventType
from app.services.sensor_state_service import SensorState


def _map_event_to_sensor_flag(event_type: EventType, sensor_state: SensorState) -> int:
    if event_type == EventType.FIRE:
        return sensor_state.fire_risk
    if event_type == EventType.FALL:
        return sensor_state.fall_risk
    # 默认：暴力/可疑行为 -> 使用声音风险
    return sensor_state.violence_risk


def fuse_risk(
    event_type: EventType,
    model_confidence: float,
    sensor_state: Optional[SensorState],
    boost: float = 0.2,
) -> Dict:
    sensor_flag = 0
    if sensor_state:
        sensor_flag = _map_event_to_sensor_flag(event_type, sensor_state)

    if sensor_flag and model_confidence > 0:
        decision = "confirmed"
        confidence = min(1.0, model_confidence + boost)
    elif model_confidence > 0:
        decision = "suspected"
        confidence = model_confidence
    elif sensor_flag:
        decision = "sensor_only"
        confidence = 0.6
    else:
        decision = "none"
        confidence = 0.0

    priority = max(1, min(10, int(confidence * 10) + (2 if sensor_flag else 0)))

    return {
        "decision": decision,
        "confidence": confidence,
        "sensor_flag": sensor_flag,
        "priority": priority,
    }
