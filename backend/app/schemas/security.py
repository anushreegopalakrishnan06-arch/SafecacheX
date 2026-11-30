import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class SecurityEventResponse(BaseModel):
    id: str
    tenant_id: Optional[str] = None
    request_id: Optional[str] = None
    event_type: str
    severity: str
    detected_payload: Optional[str] = None
    action_taken: str
    details: Optional[Dict[str, Any]] = None
    created_at: datetime.datetime


class SecurityMetrics(BaseModel):
    total_events: int
    critical_events: int
    high_events: int
    prompt_injections_blocked: int
    cache_poisoning_blocked: int
    threat_block_rate: float
