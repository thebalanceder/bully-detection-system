from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Optional, List


@dataclass
class SensorState:
    device_id: str
    location: str
    temp: Optional[float]
    smoke: Optional[float]
    sound: Optional[float]
    fire_risk: int
    violence_risk: int
    fall_risk: int
    updated_at: datetime

    def to_dict(self) -> Dict:
        return {
            "device_id": self.device_id,
            "location": self.location,
            "temp": self.temp,
            "smoke": self.smoke,
            "sound": self.sound,
            "fire_risk": self.fire_risk,
            "violence_risk": self.violence_risk,
            "fall_risk": self.fall_risk,
            "updated_at": self.updated_at.isoformat(),
        }


class SensorStateService:
    def __init__(self, cooldown_seconds: int = 30):
        self._states: Dict[str, SensorState] = {}
        self._last_event_at: Dict[str, datetime] = {}
        self.cooldown = timedelta(seconds=cooldown_seconds)

    def update_state(
        self,
        device_id: str,
        location: str,
        temp: Optional[float],
        smoke: Optional[float],
        sound: Optional[float],
        fire_risk: int,
        violence_risk: int,
        fall_risk: int,
        timestamp: Optional[datetime] = None,
    ) -> SensorState:
        now = timestamp or datetime.utcnow()
        state = SensorState(
            device_id=device_id,
            location=location,
            temp=temp,
            smoke=smoke,
            sound=sound,
            fire_risk=fire_risk,
            violence_risk=violence_risk,
            fall_risk=fall_risk,
            updated_at=now,
        )
        self._states[device_id] = state
        return state

    def get_state(self, device_id: str) -> Optional[SensorState]:
        return self._states.get(device_id)

    def get_latest_state(self) -> Optional[SensorState]:
        if not self._states:
            return None
        return max(self._states.values(), key=lambda s: s.updated_at)

    def list_states(self) -> List[SensorState]:
        return list(self._states.values())

    def should_emit(self, key: str) -> bool:
        last_time = self._last_event_at.get(key)
        if not last_time:
            return True
        return datetime.utcnow() - last_time >= self.cooldown

    def mark_emitted(self, key: str):
        self._last_event_at[key] = datetime.utcnow()


sensor_state_service: Optional[SensorStateService] = None


def get_sensor_state_service() -> SensorStateService:
    global sensor_state_service
    if sensor_state_service is None:
        sensor_state_service = SensorStateService()
    return sensor_state_service
