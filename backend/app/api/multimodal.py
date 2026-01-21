"""
多模态风险上报与融合接口

对接链路：
视频流 → YOLO(物品) → 物品风险分
视频流 → I3D(行为) → 行为风险分
音频流 → VGGish → 音频风险分
      ↓
  （可插拔）融合层 → 总风险评分 → 写入事件/推送告警
"""

import os
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.models.database import get_db
from app.models.models import Event, EventStatus, EventType
from app.schemas.schemas import (
    FusionResult,
    MultimodalReportResponse,
    MultimodalRiskReport,
)
from app.security.auth import get_current_user_optional
from app.services.multimodal_fusion_service import fuse_multimodal_risk
from app.services.sensor_state_service import get_sensor_state_service
from app.websocket.connection_manager import manager


router = APIRouter(prefix="/multimodal", tags=["多模态风险"])


def _verify_api_key(api_key: Optional[str]) -> bool:
    expected = os.getenv("MODEL_REPORT_API_KEY")
    if not expected:
        # 未配置则不启用API Key校验（开发环境更方便）
        return True
    return bool(api_key) and api_key == expected


def _default_event_types_from_scores(report: MultimodalRiskReport) -> List[EventType]:
    """
    event_types 为空时的启发式兜底：
    - 行为/音频 -> 肢体冲突
    - 物品 -> 危险物品（可后续根据objects细分到火灾等）
    """
    types: List[EventType] = []
    if report.scores.video_behavior is not None or report.scores.audio is not None:
        types.append(EventType.PHYSICAL_CONFLICT)
    if report.scores.video_object is not None:
        types.append(EventType.DANGEROUS_OBJECT)
    if not types:
        types.append(EventType.OTHER)
    # 去重保持顺序
    dedup = []
    for t in types:
        if t not in dedup:
            dedup.append(t)
    return dedup


@router.post(
    "/report",
    response_model=MultimodalReportResponse,
    status_code=status.HTTP_201_CREATED,
)
async def report_multimodal_risk(
    report: MultimodalRiskReport,
    db: Session = Depends(get_db),
    api_key: Optional[str] = Query(None, description="模型/终端上报API Key（可选，配置MODEL_REPORT_API_KEY后启用）"),
    current_user=Depends(get_current_user_optional),
):
    """
    多模态风险上报：
    - 可只上报分数：系统广播 risk_update（不落库）
    - 也可直接创建事件：系统写入 events + 广播 new_alert
    """
    if current_user is None and not _verify_api_key(api_key):
        raise HTTPException(status_code=401, detail="未授权：缺少有效token或api_key")

    ts = report.timestamp or datetime.utcnow()
    location = report.location or report.device_id

    event_types = report.event_types or _default_event_types_from_scores(report)

    sensor_service = get_sensor_state_service()
    sensor_state = sensor_service.get_state(report.device_id) or sensor_service.get_latest_state()

    fusion_results: List[FusionResult] = []
    created_event_ids: List[str] = []

    for event_type in event_types:
        fusion = fuse_multimodal_risk(
            event_type=event_type,
            video_object_score=report.scores.video_object,
            video_behavior_score=report.scores.video_behavior,
            audio_score=report.scores.audio,
            sensor_state=sensor_state,
        )

        fusion_results.append(
            FusionResult(
                event_type=event_type,
                decision=fusion["decision"],
                confidence=fusion["confidence"],
                priority=fusion["priority"],
                explain=fusion["explain"],
            )
        )

        if not report.create_events:
            continue

        # 只有 suspected/confirmed/sensor_only 才创建事件
        if fusion["decision"] == "none":
            continue

        event_id = f"mm_{report.device_id}_{event_type.name}_{ts.strftime('%Y%m%d%H%M%S')}"

        event_metadata = {
            "source": "multimodal",
            "device_id": report.device_id,
            "timestamp": ts.isoformat(),
            "scores": {
                "video_object": report.scores.video_object,
                "video_behavior": report.scores.video_behavior,
                "audio": report.scores.audio,
            },
            "fusion": {
                "decision": fusion["decision"],
                "confidence": fusion["confidence"],
                "priority": fusion["priority"],
                "explain": fusion["explain"],
                "version": os.getenv("FUSION_VERSION", "mm-noisy-or-v1"),
            },
            "sensor": sensor_state.to_dict() if sensor_state else None,
        }
        if report.evidence is not None:
            event_metadata["evidence"] = report.evidence.model_dump()

        event = Event(
            event_id=event_id,
            occurred_at=ts,
            location=location,
            event_type=event_type,
            confidence=fusion["confidence"],
            video_urls=(report.evidence.video_urls if report.evidence else []) or [],
            audio_urls=(report.evidence.audio_urls if report.evidence else []) or [],
            video_segments={},
            event_metadata=event_metadata,
            status=EventStatus.PENDING,
            priority=fusion["priority"],
            created_by=(current_user.id if current_user else None),
        )

        db.add(event)
        db.commit()
        db.refresh(event)

        created_event_ids.append(event.event_id)

        alert_message = {
            "type": "new_alert",
            "event_id": event.event_id,
            "location": event.location,
            "event_type": event.event_type.value,
            "confidence": event.confidence,
            "occurred_at": event.occurred_at.isoformat(),
            "priority": event.priority,
            "source": "multimodal",
            "decision": fusion["decision"],
        }
        await manager.broadcast_to_all(alert_message)

    # 广播risk_update（给看板/前端实时展示用，包含总风险评分/决策）
    risk_update_message = {
        "type": "risk_update",
        "device_id": report.device_id,
        "location": location,
        "timestamp": ts.isoformat(),
        "scores": {
            "video_object": report.scores.video_object,
            "video_behavior": report.scores.video_behavior,
            "audio": report.scores.audio,
        },
        "fusion": [
            {
                "event_type": r.event_type.value,
                "decision": r.decision,
                "confidence": r.confidence,
                "priority": r.priority,
            }
            for r in fusion_results
        ],
        "sensor": sensor_state.to_dict() if sensor_state else None,
        "created_event_ids": created_event_ids,
    }
    await manager.broadcast_to_all(risk_update_message)

    return MultimodalReportResponse(
        message="ok",
        device_id=report.device_id,
        location=location,
        timestamp=ts,
        fusion=fusion_results,
        created_event_ids=created_event_ids,
    )

