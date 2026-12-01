from typing import Optional
from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.benchmark import BenchmarkReportResponse, BenchmarkRunRequest
from app.services.analytics.benchmark_runner import benchmark_runner

router = APIRouter()


@router.get("/scenarios", summary="List default benchmark evaluation scenarios")
def get_benchmark_scenarios():
    """Returns the built-in trap scenarios evaluated by the 3-way benchmark."""
    return {"scenarios": benchmark_runner.get_default_scenarios()}


@router.post("/run", response_model=BenchmarkReportResponse, summary="Execute Dynamic 3-Way Empirical Benchmark")
def execute_benchmark(
    payload: Optional[BenchmarkRunRequest] = Body(default=None),
    db: Session = Depends(get_db),
):
    """
    Executes an empirical benchmark comparing 3 architectures dynamically with live settings:
    1. No-Cache (Direct LLM Calls)
    2. Pure Semantic Cache (Cosine Similarity >= live threshold without Trust Validation)
    3. SafeCache X (Trust-Aware, Multi-Dimensional, Grounded & Defended)
    Supports custom scenarios and live DB cache entry evaluation.
    """
    custom_cases = payload.custom_cases if payload else None
    include_live_db = payload.include_live_db if payload else False
    return benchmark_runner.run_benchmark(
        db=db,
        custom_cases=custom_cases,
        include_live_db=include_live_db,
    )
