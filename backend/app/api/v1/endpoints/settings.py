from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.settings import SystemSettingsSchema, SystemSettingsUpdateSchema
from app.services.config.settings_manager import settings_manager

router = APIRouter()


@router.get("", response_model=SystemSettingsSchema, summary="Get Active System Configuration")
def get_system_settings(db: Session = Depends(get_db)):
    """
    Returns active configuration across all modules:
    - Similarity Thresholds
    - Multi-dimensional Trust Weights
    - Model Router Defaults & Complexity Thresholds
    - Security screening toggles
    - Cache Eviction quotas and strategies
    """
    return settings_manager.get_settings(db=db)


@router.put("", response_model=SystemSettingsSchema, summary="Update System Configuration")
def update_system_settings(
    updates: SystemSettingsUpdateSchema,
    db: Session = Depends(get_db),
):
    """
    Updates runtime settings dynamically and persists them to the database.
    """
    return settings_manager.update_settings(updates=updates, db=db)


@router.post("/reset", response_model=SystemSettingsSchema, summary="Reset Settings to Defaults")
def reset_system_settings(db: Session = Depends(get_db)):
    """
    Resets all system configurations back to factory defaults.
    """
    return settings_manager.reset_to_defaults(db=db)
