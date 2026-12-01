import logging
from sqlalchemy.orm import Session
from app.models.entities import SystemSetting
from app.schemas.settings import SystemSettingsSchema, SystemSettingsUpdateSchema

logger = logging.getLogger("safecache.settings")

SETTINGS_DB_KEY = "global_system_configuration"


class SettingsManager:
    """
    Module 18: System Settings & Configuration Panel Manager
    Manages live runtime parameters for:
    - Cosine similarity candidate thresholds
    - Multi-dimensional TDO trust weights
    - Model router complexity cutoffs and default models
    - Security screening sensitivities
    - Cache eviction strategies and quotas
    """

    def __init__(self):
        self._cached_settings: SystemSettingsSchema = SystemSettingsSchema()

    def get_settings(self, db: Session) -> SystemSettingsSchema:
        """Retrieves active configuration from DB or returns defaults."""
        record = db.query(SystemSetting).filter(SystemSetting.key == SETTINGS_DB_KEY).first()
        if record and record.value:
            try:
                self._cached_settings = SystemSettingsSchema(**record.value)
            except Exception as e:
                logger.warning(f"Failed to parse stored settings: {e}. Using defaults.")
                self._cached_settings = SystemSettingsSchema()
        else:
            self._cached_settings = SystemSettingsSchema()
        return self._cached_settings

    def update_settings(self, updates: SystemSettingsUpdateSchema, db: Session) -> SystemSettingsSchema:
        """Applies dynamic updates and persists to database."""
        current = self.get_settings(db)
        current_data = current.model_dump()

        update_dict = updates.model_dump(exclude_unset=True)
        for k, v in update_dict.items():
            if v is not None:
                current_data[k] = v

        updated_settings = SystemSettingsSchema(**current_data)
        self._cached_settings = updated_settings

        record = db.query(SystemSetting).filter(SystemSetting.key == SETTINGS_DB_KEY).first()
        if not record:
            record = SystemSetting(
                key=SETTINGS_DB_KEY,
                value=updated_settings.model_dump(),
                description="Global SafeCache X runtime configuration",
            )
            db.add(record)
        else:
            record.value = updated_settings.model_dump()

        db.commit()
        db.refresh(record)
        logger.info("System settings updated successfully.")
        return updated_settings

    def reset_to_defaults(self, db: Session) -> SystemSettingsSchema:
        """Resets all settings back to pristine production defaults."""
        default_settings = SystemSettingsSchema()
        self._cached_settings = default_settings

        record = db.query(SystemSetting).filter(SystemSetting.key == SETTINGS_DB_KEY).first()
        if record:
            record.value = default_settings.model_dump()
            db.commit()

        logger.info("System settings reset to defaults.")
        return default_settings


settings_manager = SettingsManager()
