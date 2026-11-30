from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.database import get_db
from app.core.config import settings

router = APIRouter()


@router.get("/health", summary="System Health and Readiness Check")
def health_check(db: Session = Depends(get_db)):
    """Checks database connectivity, configuration status, and runtime environment."""
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = f"unhealthy: {str(exc)}"

    return {
        "status": "healthy" if "unhealthy" not in db_status else "degraded",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
        "phase": "Phase 1: Foundation",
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
            "strong": settings.SIMILARITY_STRONG_THRESHOLD,
            "potential": settings.SIMILARITY_POTENTIAL_THRESHOLD,
            "weak": settings.SIMILARITY_WEAK_THRESHOLD,
        }
    }
