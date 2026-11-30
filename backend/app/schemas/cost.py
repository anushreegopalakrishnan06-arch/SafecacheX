from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class CostAnalytics(BaseModel):
    total_queries: int
    cache_hits: int
    cache_misses: int
    cache_hit_rate: float
    actual_operational_cost: float
    counterfactual_cost: float
    net_savings: float
    savings_percentage: float
    total_tokens_saved: int
    cost_breakdown: Dict[str, float]


class EvictionPolicyRequest(BaseModel):
    policy: str = Field("cost_weighted", pattern="^(lru|lfu|cost_weighted)$")
    target_count_to_evict: int = Field(5, ge=1, le=100)
    tenant_id: Optional[str] = "default-tenant"


class EvictionResult(BaseModel):
    policy: str
    evicted_count: int
    evicted_entry_ids: List[str]
    freed_memory_estimated_bytes: int
