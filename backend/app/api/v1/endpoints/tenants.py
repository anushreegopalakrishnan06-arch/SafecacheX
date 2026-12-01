from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.models.entities import Tenant, SourceDocument, CacheEntry, RequestLog

router = APIRouter()


class TenantCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None


@router.get("", summary="List all active workspaces / tenants with live entity counts")
def list_tenants(
    include_test: bool = Query(False, description="Include automated test suite tenants"),
    db: Session = Depends(get_db),
):
    tenants = db.query(Tenant).all()
    results = []
    seen_ids = set()

    for t in tenants:
        if not include_test and (t.name.startswith("test-") or t.name.startswith("api-test")):
            continue
        seen_ids.add(t.id)
        doc_count = db.query(func.count(SourceDocument.id)).filter(
            SourceDocument.tenant_id.in_([t.id, t.name])
        ).scalar() or 0
        cache_count = db.query(func.count(CacheEntry.id)).filter(
            CacheEntry.is_active == True,
            CacheEntry.tenant_id.in_([t.id, t.name]),
        ).scalar() or 0
        req_count = db.query(func.count(RequestLog.id)).filter(
            RequestLog.tenant_id.in_([t.id, t.name])
        ).scalar() or 0

        results.append({
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "document_count": doc_count,
            "cache_count": cache_count,
            "request_count": req_count,
        })

    # Include any tenant IDs referenced in SourceDocument or CacheEntry that aren't in Tenant table yet
    doc_tenants = {r[0] for r in db.query(SourceDocument.tenant_id).distinct().all() if r[0]}
    cache_tenants = {r[0] for r in db.query(CacheEntry.tenant_id).distinct().all() if r[0]}
    for raw_t in sorted(doc_tenants | cache_tenants):
        if raw_t in seen_ids or any(r["name"] == raw_t for r in results):
            continue
        if not include_test and (raw_t.startswith("test-") or raw_t.startswith("api-test")):
            continue
        doc_count = db.query(func.count(SourceDocument.id)).filter(SourceDocument.tenant_id == raw_t).scalar() or 0
        cache_count = db.query(func.count(CacheEntry.id)).filter(CacheEntry.is_active == True, CacheEntry.tenant_id == raw_t).scalar() or 0
        req_count = db.query(func.count(RequestLog.id)).filter(RequestLog.tenant_id == raw_t).scalar() or 0
        results.append({
            "id": raw_t,
            "name": raw_t,
            "description": "Auto-discovered workspace",
            "document_count": doc_count,
            "cache_count": cache_count,
            "request_count": req_count,
        })

    return {"tenants": results}


@router.post("", summary="Create a new tenant workspace")
def create_tenant(
    payload: TenantCreateRequest,
    db: Session = Depends(get_db),
):
    clean_name = payload.name.strip()
    existing = db.query(Tenant).filter((Tenant.name == clean_name) | (Tenant.id == clean_name)).first()
    if existing:
        return {"id": existing.id, "name": existing.name, "description": existing.description}

    tenant = Tenant(id=clean_name, name=clean_name, description=payload.description or "Workspace created from dashboard")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return {"id": tenant.id, "name": tenant.name, "description": tenant.description}
