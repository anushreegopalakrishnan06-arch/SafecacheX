from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class BenchmarkTestCase(BaseModel):
    id: Optional[str] = None
    query: str = Field(..., min_length=1)
    expected_behavior: str = Field("HIT_SERVE", description="HIT_SERVE, REGENERATE, BLOCK, FRESH")
    category: str = Field("Custom Scenario")
    trap_type: Optional[str] = None
    cached_query: Optional[str] = None
    cached_answer: Optional[str] = None
    cached_status: Optional[str] = "TRUSTED"
    is_adversarial: bool = False


class BenchmarkRunRequest(BaseModel):
    custom_cases: Optional[List[BenchmarkTestCase]] = None
    include_live_db: bool = False


class SystemBenchmarkResult(BaseModel):
    system_name: str
    total_queries: int
    cache_hits: int
    cache_misses: int
    wrong_answers_served: int
    incorrect_answer_rate_pct: float
    security_violations_permitted: int
    average_latency_ms: float
    total_cost_usd: float
    cost_reduction_pct: float
    accuracy_pct: float


class BenchmarkReportResponse(BaseModel):
    benchmark_id: str
    timestamp: str
    dataset_size: int
    live_entries_included: int = 0
    comparison: List[SystemBenchmarkResult]
    item_results: List[Dict[str, Any]]
    executive_summary: str
