from typing import Optional
from pydantic import BaseModel, Field


class SystemSettingsSchema(BaseModel):
    # Similarity Thresholds
    strong_threshold: float = Field(0.95, ge=0.5, le=1.0, description="Minimum cosine similarity for STRONG candidate")
    potential_threshold: float = Field(0.85, ge=0.5, le=1.0, description="Minimum cosine similarity for POTENTIAL candidate")
    weak_threshold: float = Field(0.70, ge=0.5, le=1.0, description="Minimum cosine similarity for WEAK candidate")

    # Trust Weights
    semantic_weight: float = Field(0.35, ge=0.0, le=1.0)
    intent_weight: float = Field(0.20, ge=0.0, le=1.0)
    entity_weight: float = Field(0.15, ge=0.0, le=1.0)
    attribute_weight: float = Field(0.10, ge=0.0, le=1.0)
    freshness_weight: float = Field(0.10, ge=0.0, le=1.0)
    numerical_weight: float = Field(0.10, ge=0.0, le=1.0)

    # Model Router
    default_cheap_model: str = Field("gemini-flash-latest")
    default_powerful_model: str = Field("gemini-pro-latest")
    default_local_model: str = Field("local-deterministic")
    complexity_threshold: float = Field(0.45, ge=0.1, le=0.9)

    # Security
    pii_masking_enabled: bool = Field(True)
    prompt_injection_detection_enabled: bool = Field(True)
    quarantine_unverified_entries: bool = Field(True)

    # Eviction
    default_eviction_strategy: str = Field("COST_WEIGHTED", description="LRU, LFU, or COST_WEIGHTED")
    max_cache_entries: int = Field(10000, ge=10, le=1000000)
    default_ttl_hours: int = Field(168, ge=1, le=8760)


class SystemSettingsUpdateSchema(BaseModel):
    strong_threshold: Optional[float] = None
    potential_threshold: Optional[float] = None
    weak_threshold: Optional[float] = None

    semantic_weight: Optional[float] = None
    intent_weight: Optional[float] = None
    entity_weight: Optional[float] = None
    attribute_weight: Optional[float] = None
    freshness_weight: Optional[float] = None
    numerical_weight: Optional[float] = None

    default_cheap_model: Optional[str] = None
    default_powerful_model: Optional[str] = None
    default_local_model: Optional[str] = None
    complexity_threshold: Optional[float] = None

    pii_masking_enabled: Optional[bool] = None
    prompt_injection_detection_enabled: Optional[bool] = None
    quarantine_unverified_entries: Optional[bool] = None

    default_eviction_strategy: Optional[str] = None
    max_cache_entries: Optional[int] = None
    default_ttl_hours: Optional[int] = None
