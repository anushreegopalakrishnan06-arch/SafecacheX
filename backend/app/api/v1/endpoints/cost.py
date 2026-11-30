from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.cost import CostAnalytics, EvictionPolicyRequest, EvictionResult
from app.services.cache.cost_eviction_engine import cost_eviction_engine

router = APIRouter()


@router.get("/analytics", response_model=CostAnalytics, summary="Retrieve comprehensive operational expenses and counterfactual savings")
def get_cost_analytics(
    tenant_id: Optional[str] = "all",
    db: Session = Depends(get_db),
):
    return cost_eviction_engine.compute_analytics(db, tenant_id=tenant_id)


@router.post("/evict", response_model=EvictionResult, summary="Execute intelligent cache eviction (LRU, LFU, Cost-Weighted)")
def evict_cache(
    request: EvictionPolicyRequest,
    db: Session = Depends(get_db),
):
    return cost_eviction_engine.evict_entries(
        db=db,
        policy=request.policy,
        target_count=request.target_count_to_evict,
        tenant_id=request.tenant_id,
    )
