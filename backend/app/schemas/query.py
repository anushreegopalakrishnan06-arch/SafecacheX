from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class TrustDecision(str, Enum):
    SERVE = "SERVE"
    REVALIDATE = "REVALIDATE"
    REGENERATE = "REGENERATE"
    REJECT = "REJECT"
    QUARANTINE = "QUARANTINE"


class RoutingMode(str, Enum):
    AUTO = "auto"
    MANUAL = "manual"


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000, description="The user query text")
    tenant_id: Optional[str] = Field("default-tenant", description="Tenant identifier for isolation")
    user_id: Optional[str] = Field(None, description="Optional user identifier")
    routing_mode: RoutingMode = Field(RoutingMode.AUTO, description="LLM routing mode: auto or manual")
    forced_model: Optional[str] = Field(None, description="Model to use when routing_mode is manual")
    bypass_cache: bool = Field(False, description="Whether to bypass semantic cache")
    context_filters: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Metadata filters for RAG/Cache")


class MultiDimScore(BaseModel):
    semantic_similarity: float = 0.0
    intent_similarity: float = 0.0
    entity_matching: float = 0.0
    attribute_matching: float = 0.0
    context_compatibility: float = 0.0
    numerical_consistency: float = 0.0
    freshness_score: float = 1.0
    tenant_compatibility: float = 1.0
    overall_weighted_score: float = 0.0
    mismatch_flags: List[str] = Field(default_factory=list)


class TraceMetadata(BaseModel):
    request_id: str
    cache_hit: bool = False
    similarity_score: Optional[float] = None
    multi_dim_analysis: Optional[MultiDimScore] = None
    tdo_decision: Optional[TrustDecision] = None
    wrong_cache_candidate_detected: bool = False
    rejection_reason: Optional[str] = None
    selected_model: Optional[str] = None
    routing_category: Optional[str] = None  # cheap, powerful, local
    token_usage: Dict[str, int] = Field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0})
    latency_ms: float = 0.0
    estimated_cost: float = 0.0
    estimated_saved_cost: float = 0.0
    cache_admission_status: Optional[str] = None  # ADMITTED, SKIPPED, DUPLICATE, QUARANTINED
    grounding_verdict: Optional[str] = None
    grounding_score: Optional[float] = None
    source_documents: List[str] = Field(default_factory=list)


class QueryResponse(BaseModel):
    request_id: str
    query: str
    answer: str
    source: str  # "cache" or "llm_fresh" or "rejected"
    trace: TraceMetadata


class NormalizedQuery(BaseModel):
    raw_query: str
    cleaned_query: str
    normalized_query: str
    intent: Optional[str] = None
    entities: List[str] = Field(default_factory=list)
    numerical_values: List[str] = Field(default_factory=list)
    embedding: Optional[List[float]] = None
    pii_detected: bool = False
    masked_query: Optional[str] = None
