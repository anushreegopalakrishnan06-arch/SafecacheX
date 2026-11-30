from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.core.database import get_db
from app.models.entities import CacheEntry, User
from app.schemas.cache import (
    CacheEntryCreate,
    CacheEntryOut,
    CacheListResponse,
)
from app.services.cache.cache_engine import cache_engine
from app.services.query.processor import query_processor
from app.services.query.embedding import embedding_service
from app.services.gateway.auth_service import get_optional_user

router = APIRouter()


@router.get("", response_model=CacheListResponse, summary="List semantic cache entries")
def list_cache_entries(
    tenant_id: Optional[str] = Query(None, description="Optional tenant ID or name filter; omit to list all"),
    search: Optional[str] = None,
    trust_status: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    query = select(CacheEntry).where(CacheEntry.is_active == True)

    if tenant_id:
        from app.models.entities import Tenant
        t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
        matched_id = t.id if t else tenant_id
        query = query.where(CacheEntry.tenant_id == matched_id)
    if trust_status:
        query = query.where(CacheEntry.trust_status == trust_status)
    if search:
        search_filter = f"%{search}%"
        query = query.where(
            (CacheEntry.query.ilike(search_filter)) | (CacheEntry.answer.ilike(search_filter))
        )

    # Total count
    count_stmt = select(func.count()).select_from(query.subquery())
    total = db.execute(count_stmt).scalar() or 0

    # Pagination
    offset = (page - 1) * limit
    items_stmt = query.order_by(CacheEntry.created_at.desc()).offset(offset).limit(limit)
    items = db.execute(items_stmt).scalars().all()

    return CacheListResponse(
        items=[CacheEntryOut.model_validate(item) for item in items],
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/{entry_id}", response_model=CacheEntryOut, summary="Inspect cache entry details")
def get_cache_entry(
    entry_id: str,
    db: Session = Depends(get_db),
):
    entry = db.execute(select(CacheEntry).where(CacheEntry.id == entry_id)).scalar_one_or_none()
    if not entry or not entry.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cache entry not found")
    return CacheEntryOut.model_validate(entry)


@router.post("", response_model=CacheEntryOut, summary="Admit or seed a verified cache entry")
def create_cache_entry(
    entry_in: CacheEntryCreate,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    eff_tenant = entry_in.tenant_id or (user.tenant_id if user else "default-tenant")

    # Normalize query & compute embedding
    processed = query_processor.process(entry_in.query)
    embedding = embedding_service.get_embedding(processed.normalized_query)

    entry = cache_engine.admit_entry(
        db=db,
        query=entry_in.query,
        normalized_query=processed.normalized_query,
        answer=entry_in.answer,
        embedding=embedding,
        tenant_id=eff_tenant,
        source_document_id=entry_in.source_document_id,
        document_version=entry_in.document_version,
        document_hash=entry_in.document_hash,
        trust_status=entry_in.trust_status,
        trust_score=entry_in.trust_score,
        model_used=entry_in.model_used,
        generation_cost=entry_in.generation_cost,
    )
    return CacheEntryOut.model_validate(entry)


@router.delete("/{entry_id}", summary="Delete and invalidate a cache entry")
def delete_cache_entry(
    entry_id: str,
    db: Session = Depends(get_db),
):
    success = cache_engine.invalidate_entry(db, entry_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cache entry not found")
    return {"message": "Cache entry successfully invalidated", "id": entry_id}
