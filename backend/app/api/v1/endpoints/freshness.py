from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.cache.freshness_engine import knowledge_freshness_engine

router = APIRouter()


@router.post("/scan", summary="Run knowledge freshness reconciliation scan")
def run_freshness_scan(
    tenant_id: str = Query("default-tenant"),
    db: Session = Depends(get_db),
):
    return knowledge_freshness_engine.scan_and_reconcile(db, tenant_id=tenant_id)


@router.get("/stale", summary="List outdated cache entries awaiting update")
def list_stale_entries(
    tenant_id: str = Query("default-tenant"),
    db: Session = Depends(get_db),
):
    return knowledge_freshness_engine.list_stale_entries(db, tenant_id=tenant_id)
