from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.database import get_db
from app.core.config import settings
from app.models.entities import CacheEntry, SourceDocument, RequestLog, ModelRegistry
from app.services.config.settings_manager import settings_manager

router = APIRouter()


@router.get("/health", summary="System Health and Readiness Check")
def health_check(db: Session = Depends(get_db)):
    """Checks database connectivity, live runtime configuration, and active entity counts."""
    db_status = "connected"
    cache_count = 0
    doc_count = 0
    req_count = 0
    model_count = 0

    try:
        db.execute(text("SELECT 1"))
        cache_count = db.query(CacheEntry).filter(CacheEntry.is_active == True).count()
        doc_count = db.query(SourceDocument).count()
        req_count = db.query(RequestLog).count()
        model_count = db.query(ModelRegistry).filter(ModelRegistry.is_active == True).count()
    except Exception as exc:
        db_status = f"unhealthy: {str(exc)}"

    live_settings = settings_manager.get_settings(db)

    return {
        "status": "healthy" if "unhealthy" not in db_status else "degraded",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
        "phase": "Production Runtime (18 Active Modules)",
        "database": {
            "status": db_status,
            "engine": "sqlite" if "sqlite" in settings.DATABASE_URL else "postgresql"
        },
        "embedding_service": {
            "model": settings.EMBEDDING_MODEL_NAME,
            "dimension": settings.EMBEDDING_DIMENSION,
            "status": "active"
        },
        "thresholds": {
            "strong": live_settings.strong_threshold,
            "potential": live_settings.potential_threshold,
            "weak": live_settings.weak_threshold,
        },
        "live_counts": {
            "cache_entries": cache_count,
            "source_documents": doc_count,
            "total_requests": req_count,
            "registered_models": model_count,
        },
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }
