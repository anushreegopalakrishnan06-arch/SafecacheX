from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
import datetime


class CandidateTier(str):
    STRONG = "STRONG"          # 0.95 - 1.00
    POTENTIAL = "POTENTIAL"    # 0.85 - 0.94
    WEAK = "WEAK"              # 0.70 - 0.84
    MISS = "MISS"              # < 0.70


class CacheCandidate(BaseModel):
    entry_id: str
    vector_id: str
    query: str
    answer: str
    similarity_score: float
    candidate_tier: str
    tenant_id: str
    source_document_id: Optional[str] = None
    document_version: int = 1
    document_hash: Optional[str] = None
    trust_status: str = "TRUSTED"
    trust_score: float = 1.0
    access_count: int = 0
    created_at: Optional[datetime.datetime] = None


class CacheEntryCreate(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    answer: str = Field(..., min_length=1)
    tenant_id: str = "default-tenant"
    source_document_id: Optional[str] = None
    document_version: int = 1
    document_hash: Optional[str] = None
    trust_status: str = "TRUSTED"
    trust_score: float = 1.0
    model_used: Optional[str] = "seed_entry"
    generation_cost: float = 0.0


class CacheEntryOut(BaseModel):
    id: str
    tenant_id: str
    query: str
    normalized_query: str
    answer: str
    trust_status: str
    trust_score: float
    access_count: int
    source_document_id: Optional[str] = None
    document_version: int
    document_hash: Optional[str] = None
    model_used: Optional[str] = None
    generation_cost: float
    created_at: datetime.datetime
    last_accessed_at: datetime.datetime
    is_active: bool

    class Config:
        from_attributes = True


class CacheListResponse(BaseModel):
    items: List[CacheEntryOut]
    total: int
    page: int
    limit: int
