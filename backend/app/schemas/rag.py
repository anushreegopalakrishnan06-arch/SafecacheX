import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: str
    tenant_id: str
    title: str
    content_type: str
    current_version: int
    content_hash: str
    is_active: bool
    total_chunks: int = 0
    created_at: datetime.datetime
    updated_at: datetime.datetime


class ChunkRetrievalResult(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    document_version: int
    document_hash: str
    content: str
    similarity_score: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GroundingEvaluation(BaseModel):
    is_grounded: bool = True
    grounding_score: float = 1.0
    verdict: str = "FAITHFUL"  # FAITHFUL, PARTIAL, HALLUCINATED, UNGROUNDED
    unsupported_claims: List[str] = Field(default_factory=list)
    matched_sources: List[str] = Field(default_factory=list)
    reason: str = "Response strictly substantiated by retrieved context"
