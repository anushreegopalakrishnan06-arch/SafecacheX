from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.schemas.analytics import SystemMetricsResponse
from app.services.analytics.metrics_engine import metrics_engine

router = APIRouter()


@router.get("/metrics", response_model=SystemMetricsResponse, summary="Get Live System Analytics & Telemetry")
def get_system_metrics(
    tenant_id: Optional[str] = Query(None, description="Optional tenant boundary filter"),
    db: Session = Depends(get_db),
):
    """
    Returns real-time system metrics:
    - Overall throughput & Cache hit/miss ratio
    - P50, P95, and average latency profile
    - Wrong cache hit detection rate
    - Counterfactual LLM token and cost savings
    - Model routing distribution and TDO decision spectrum
    """
    return metrics_engine.get_system_metrics(db=db, tenant_id=tenant_id)
