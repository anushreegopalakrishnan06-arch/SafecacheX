from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class BenchmarkTestCase(BaseModel):
    id: str
    query: str
    expected_behavior: str = Field(..., description="HIT_SERVE, REGENERATE, BLOCK, FRESH")
    category: str
    trap_type: Optional[str] = None
    target_cached_query: Optional[str] = None
    target_cached_answer: Optional[str] = None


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
    comparison: List[SystemBenchmarkResult]
    item_results: List[Dict[str, Any]]
    executive_summary: str
