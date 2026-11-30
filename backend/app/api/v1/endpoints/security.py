from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.security import SecurityMetrics, SecurityEventResponse
from app.services.security.cache_security_engine import cache_security_engine

router = APIRouter()


@router.get("/metrics", response_model=SecurityMetrics, summary="Retrieve real-time security threat telemetry")
def get_security_metrics(
    tenant_id: Optional[str] = "all",
    db: Session = Depends(get_db),
):
    return cache_security_engine.get_security_metrics(db, tenant_id=tenant_id)


@router.get("/events", response_model=List[SecurityEventResponse], summary="List security incidents and injection attempts")
def list_security_events(
    tenant_id: Optional[str] = "all",
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    events = cache_security_engine.list_security_events(db, tenant_id=tenant_id, limit=limit)
    return [
        SecurityEventResponse(
            id=e.id,
            tenant_id=e.tenant_id,
            request_id=e.request_id,
            event_type=e.event_type,
            severity=e.severity,
            detected_payload=e.detected_payload,
            action_taken=e.action_taken,
            details=e.details,
            created_at=e.created_at,
        )
        for e in events
    ]


@router.post("/scan", summary="Scan an arbitrary prompt or query for security threats")
def scan_prompt(
    payload: str = Query(..., min_length=1),
    tenant_id: str = "default-tenant",
    db: Session = Depends(get_db),
):
    is_safe, threat, severity = cache_security_engine.inspect_query(db, payload, tenant_id)
    return {
        "is_safe": is_safe,
        "threat_detected": threat,
        "severity": severity,
        "action": "BLOCKED" if not is_safe else "ALLOWED",
    }
