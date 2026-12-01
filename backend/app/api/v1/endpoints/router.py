from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.database import get_db
from app.models.entities import ModelRegistry
from app.schemas.router import ModelInfo, RoutingDecision, ModelCreateRequest, ModelUpdateRequest
from app.services.router.model_router import model_router
from app.services.query.processor import query_processor
from app.services.config.settings_manager import settings_manager

router = APIRouter()


@router.get("/models", response_model=List[ModelInfo], summary="List all registered LLM models")
def list_models(
    active_only: bool = Query(True, description="Filter for active models only"),
    db: Session = Depends(get_db),
):
    models = model_router.get_models(db, active_only=active_only)
    return [
        ModelInfo(
            id=m.id,
            model_name=m.model_name,
            provider=m.provider,
            category=m.category,
            cost_per_1k_input_tokens=m.cost_per_1k_input_tokens,
            cost_per_1k_output_tokens=m.cost_per_1k_output_tokens,
            max_tokens=m.max_tokens,
            is_available=m.is_available,
            is_active=m.is_active,
            priority=m.priority,
            capabilities=m.capabilities or [],
        )
        for m in models
    ]


@router.post("/models", response_model=ModelInfo, summary="Register a new LLM model dynamically")
def register_model(
    payload: ModelCreateRequest,
    db: Session = Depends(get_db),
):
    existing = db.execute(select(ModelRegistry).where(ModelRegistry.model_name == payload.model_name)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail=f"Model '{payload.model_name}' already registered")

    model = ModelRegistry(
        model_name=payload.model_name,
        provider=payload.provider,
        category=payload.category.value,
        cost_per_1k_input_tokens=payload.cost_per_1k_input_tokens,
        cost_per_1k_output_tokens=payload.cost_per_1k_output_tokens,
        max_tokens=payload.max_tokens,
        priority=payload.priority,
        capabilities=payload.capabilities,
        is_available=True,
        is_active=True,
    )
    db.add(model)
    db.commit()
    db.refresh(model)

    return ModelInfo(
        id=model.id,
        model_name=model.model_name,
        provider=model.provider,
        category=model.category,
        cost_per_1k_input_tokens=model.cost_per_1k_input_tokens,
        cost_per_1k_output_tokens=model.cost_per_1k_output_tokens,
        max_tokens=model.max_tokens,
        is_available=model.is_available,
        is_active=model.is_active,
        priority=model.priority,
        capabilities=model.capabilities or [],
    )


@router.post("/preview", response_model=RoutingDecision, summary="Preview adaptive model routing for a query")
def preview_routing(
    query: str = Query(..., min_length=1),
    routing_mode: str = Query("auto", pattern="^(auto|manual)$"),
    forced_model: Optional[str] = None,
    db: Session = Depends(get_db),
):
    live_settings = settings_manager.get_settings(db)
    proc = query_processor.process(query, mask_pii=live_settings.pii_masking_enabled)
    return model_router.route_query(
        db=db,
        query=proc,
        routing_mode=routing_mode,
        forced_model=forced_model,
        complexity_threshold=live_settings.complexity_threshold,
    )


@router.put("/models/{model_name}", response_model=ModelInfo, summary="Update model availability or pricing")
def update_model(
    model_name: str,
    payload: ModelUpdateRequest,
    db: Session = Depends(get_db),
):
    stmt = select(ModelRegistry).where(ModelRegistry.model_name == model_name)
    model = db.execute(stmt).scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found in registry")

    if payload.is_available is not None:
        model.is_available = payload.is_available
    if payload.is_active is not None:
        model.is_active = payload.is_active
    if payload.priority is not None:
        model.priority = payload.priority
    if payload.cost_per_1k_input_tokens is not None:
        model.cost_per_1k_input_tokens = payload.cost_per_1k_input_tokens
    if payload.cost_per_1k_output_tokens is not None:
        model.cost_per_1k_output_tokens = payload.cost_per_1k_output_tokens

    db.commit()
    db.refresh(model)

    return ModelInfo(
        id=model.id,
        model_name=model.model_name,
        provider=model.provider,
        category=model.category,
        cost_per_1k_input_tokens=model.cost_per_1k_input_tokens,
        cost_per_1k_output_tokens=model.cost_per_1k_output_tokens,
        max_tokens=model.max_tokens,
        is_available=model.is_available,
        is_active=model.is_active,
        priority=model.priority,
        capabilities=model.capabilities or [],
    )
