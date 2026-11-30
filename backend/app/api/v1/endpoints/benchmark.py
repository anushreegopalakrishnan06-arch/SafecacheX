from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.benchmark import BenchmarkReportResponse
from app.services.analytics.benchmark_runner import benchmark_runner

router = APIRouter()


@router.post("/run", response_model=BenchmarkReportResponse, summary="Execute 3-Way Empirical Benchmark")
def execute_benchmark(db: Session = Depends(get_db)):
    """
    Executes an empirical benchmark comparing 3 architectures on standardized traps:
    1. No-Cache (Direct LLM Calls)
    2. Pure Semantic Cache (Cosine Similarity >= 0.85 without Trust Validation)
    3. SafeCache X (Trust-Aware, Multi-Dimensional, Grounded & Defended)
    """
    return benchmark_runner.run_benchmark(db=db)
