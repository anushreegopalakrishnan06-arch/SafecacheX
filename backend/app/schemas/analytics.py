from typing import Dict, List, Any
from pydantic import BaseModel, Field


class SystemMetricsResponse(BaseModel):
    total_requests: int = Field(..., description="Total queries processed by SafeCache X")
    cache_hits: int = Field(..., description="Total successful cache hits served")
    cache_misses: int = Field(..., description="Total cache misses routed to LLMs")
    hit_rate_pct: float = Field(..., description="Percentage of requests served from cache")
    avg_latency_ms: float = Field(..., description="Average roundtrip latency in milliseconds")
    p50_latency_ms: float = Field(..., description="50th percentile (median) latency in milliseconds")
    p95_latency_ms: float = Field(..., description="95th percentile latency in milliseconds")
    wrong_hits_detected: int = Field(..., description="Incorrect cache candidates intercepted by TDO")
    wrong_hit_rate_pct: float = Field(..., description="Ratio of intercepted wrong hits to total cache lookups")
    outdated_entries_detected: int = Field(..., description="Outdated document cache entries reconciled")
    security_threats_blocked: int = Field(..., description="Prompt injection and jailbreak threats neutralized")
    total_tokens_saved: int = Field(..., description="Cumulative LLM tokens saved")
    total_cost_saved_usd: float = Field(..., description="Counterfactual financial savings in USD")
    total_cache_entries: int = Field(0, description="Total active entries in semantic cache")
    total_documents: int = Field(0, description="Total indexed RAG source documents")
    model_routing_distribution: Dict[str, int] = Field(..., description="Requests served per LLM provider/tier")
    decision_distribution: Dict[str, int] = Field(..., description="Distribution of TDO decisions")
    hourly_traffic: List[Dict[str, Any]] = Field(default_factory=list, description="Real-time traffic grouped by 4-hour time windows")
    recent_requests: List[Dict[str, Any]] = Field(default_factory=list, description="Latest live requests from the database")
