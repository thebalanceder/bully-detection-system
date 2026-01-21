"""
传感器上报接口
"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.models.database import get_db
from app.models.models import Event, EventStatus, EventType
from app.schemas.schemas import SensorReport, SensorStateResponse
from app.services.sensor_state_service import get_sensor_state_service
from app.services.fusion_service import fuse_risk
from app.websocket.connection_manager import manager

router = APIRouter(prefix="/sensors", tags=["传感器"])


@router.post("/report")
async def report_sensor(
    report: SensorReport,
    db: Session = Depends(get_db),
    create_events: bool = Query(True, description="是否根据传感器风险创建事件")
):
    service = get_sensor_state_service()
    location = report.location or report.device_id
    state = service.update_state(
        device_id=report.device_id,
        location=location,
        temp=report.temp,
        smoke=report.smoke,
        sound=report.sound,
        fire_risk=report.fire_risk,
        violence_risk=report.violence_risk,
        fall_risk=report.fall_risk,
        timestamp=report.timestamp,
    )

    created_events: List[dict] = []

    if create_events:
        risk_map = [
            (EventType.FIRE, state.fire_risk),
            (EventType.FALL, state.fall_risk),
            (EventType.PHYSICAL_CONFLICT, state.violence_risk),
        ]

        for event_type, flag in risk_map:
            if not flag:
                continue
            cooldown_key = f"{state.device_id}:{event_type.value}"
            if not service.should_emit(cooldown_key):
                continue

            fusion = fuse_risk(event_type, model_confidence=0.0, sensor_state=state)
            event = Event(
                event_id=f"sensor_{state.device_id}_{event_type.name}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                occurred_at=report.timestamp or datetime.utcnow(),
                location=location,
                event_type=event_type,
                confidence=fusion["confidence"],
                video_urls=[],
                audio_urls=[],
                video_segments={},
                event_metadata={
                    "source": "sensor",
                    "sensor": state.to_dict(),
                    "fusion": fusion,
                },
                status=EventStatus.PENDING,
                priority=fusion["priority"],
            )
            db.add(event)
            db.commit()
            db.refresh(event)
            service.mark_emitted(cooldown_key)

            alert_message = {
                "type": "new_alert",
                "event_id": event.event_id,
                "location": event.location,
                "event_type": event.event_type.value,
                "confidence": event.confidence,
                "occurred_at": event.occurred_at.isoformat(),
                "priority": event.priority,
                "source": "sensor",
            }
            await manager.broadcast_to_all(alert_message)

            created_events.append({
                "event_id": event.event_id,
                "event_type": event.event_type.value,
                "decision": fusion["decision"],
                "confidence": event.confidence,
            })

    return {
        "message": "ok",
        "state": SensorStateResponse(**state.to_dict()),
        "created_events": created_events,
    }


@router.get("/latest", response_model=Optional[SensorStateResponse])
async def get_latest_state(device_id: Optional[str] = None):
    service = get_sensor_state_service()
    state = service.get_state(device_id) if device_id else service.get_latest_state()
    return SensorStateResponse(**state.to_dict()) if state else None


@router.get("/all", response_model=List[SensorStateResponse])
async def list_states():
    service = get_sensor_state_service()
    return [SensorStateResponse(**state.to_dict()) for state in service.list_states()]
