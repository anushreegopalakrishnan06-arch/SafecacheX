from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.cache.async_verifier import async_verifier

router = APIRouter()


@router.post("/run", summary="Trigger background asynchronous cache verification cycle")
def trigger_async_verification(
    tenant_id: str = Query("default-tenant"),
    db: Session = Depends(get_db),
):
    return async_verifier.run_verification_cycle(db, tenant_id=tenant_id)


@router.get("/jobs", summary="List recent background verification jobs")
def list_jobs(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    jobs = async_verifier.list_jobs(db, limit=limit)
    return [
        {
            "id": j.id,
            "job_type": j.job_type,
            "status": j.status,
            "items_processed": j.items_processed,
            "items_updated": j.items_updated,
            "started_at": j.started_at,
            "completed_at": j.completed_at,
        }
        for j in jobs
    ]
