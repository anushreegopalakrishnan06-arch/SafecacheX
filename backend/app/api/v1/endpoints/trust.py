from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.core.database import get_db
from app.models.entities import VerificationLog, User, RequestLog, Tenant
from app.services.trust.wrong_hit_detector import wrong_hit_detector
from app.services.trust.tdo import tdo
from app.services.gateway.auth_service import get_optional_user

router = APIRouter()


@router.get("/metrics", summary="Retrieve Trust & Wrong Cache Hit Detection Metrics")
def get_trust_metrics(
    tenant_id: Optional[str] = Query(None, description="Optional tenant ID/name; omit or 'all' for global"),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    return wrong_hit_detector.get_metrics(db, tenant_id=tenant_id)


@router.get("/logs", summary="Retrieve Verification and Rejection History")
def get_verification_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    verdict: Optional[str] = None,
    tenant_id: Optional[str] = Query(None, description="Optional tenant ID/name; omit or 'all' for global"),
    db: Session = Depends(get_db),
):
    query = select(VerificationLog)
    if tenant_id and tenant_id != "all":
        t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
        resolved = t.id if t else tenant_id
        query = query.join(
            RequestLog, VerificationLog.request_id == RequestLog.id, isouter=True
        ).where(RequestLog.tenant_id == resolved)
    if verdict:
        query = query.where(VerificationLog.verdict == verdict)

    offset = (page - 1) * limit
    logs_stmt = query.order_by(desc(VerificationLog.created_at)).offset(offset).limit(limit)
    items = db.execute(logs_stmt).scalars().all()

    return {
        "items": [
            {
                "id": log.id,
                "request_id": log.request_id,
                "cache_entry_id": log.cache_entry_id,
                "verification_type": log.verification_type,
                "verdict": log.verdict,
                "confidence_score": log.confidence_score,
                "discrepancies": log.discrepancies,
                "details": log.details,
                "created_at": log.created_at,
            }
            for log in items
        ],
        "page": page,
        "limit": limit,
    }


@router.post("/quarantine/{entry_id}", summary="Quarantine a suspicious cache entry")
def quarantine_entry(
    entry_id: str,
    reason: str = Query("Flagged by administrator as suspicious or corrupted"),
    db: Session = Depends(get_db),
):
    tdo.quarantine_entry(db, entry_id, reason)
    return {"message": f"Cache entry {entry_id} successfully moved to quarantine", "reason": reason}
