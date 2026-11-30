import uuid
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, init_db
from app.models.entities import RequestLog, CacheEntry, CostRecord, SecurityEvent, SystemSetting
from app.services.analytics.metrics_engine import metrics_engine
from app.services.analytics.benchmark_runner import benchmark_runner
from app.services.config.settings_manager import settings_manager
from app.schemas.settings import SystemSettingsUpdateSchema


@pytest.fixture(scope="module", autouse=True)
def setup_phase6():
    init_db()
    session = SessionLocal()
    try:
        session.query(SystemSetting).delete()
        session.commit()
    finally:
        session.close()


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_metrics_engine_aggregation(db):
    """Verifies operational and financial telemetry calculation."""
    # Seed a sample request log
    req_id = str(uuid.uuid4())
    req = RequestLog(
        id=req_id,
        tenant_id="default-tenant",
        raw_query="What are your fees?",
        normalized_query="what are your fees",
        cache_hit=True,
        similarity_score=0.98,
        tdo_decision="SERVE",
        selected_model="gemini-flash-latest",
        latency_ms=35.0,
        output_tokens=150,
        status_code=200,
    )
    db.add(req)

    cost = CostRecord(
        request_id=req_id,
        tenant_id="default-tenant",
        llm_cost=0.0001,
        counterfactual_cost=0.0020,
        savings=0.0019,
    )
    db.add(cost)
    db.commit()

    metrics = metrics_engine.get_system_metrics(db=db)
    assert metrics.total_requests >= 1
    assert metrics.cache_hits >= 1
    assert metrics.hit_rate_pct > 0.0
    assert metrics.avg_latency_ms > 0.0
    assert metrics.total_tokens_saved >= 150
    assert metrics.total_cost_saved_usd > 0.0


def test_3way_benchmark_runner(db):
    """Executes the empirical comparison against adversarial & standard traps."""
    report = benchmark_runner.run_benchmark(db=db)

    assert report.benchmark_id.startswith("bmk-")
    assert report.dataset_size == 6
    assert len(report.comparison) == 3

    no_cache = next(c for c in report.comparison if "No-Cache" in c.system_name)
    pure_cache = next(c for c in report.comparison if "Pure Semantic" in c.system_name)
    safecache_x = next(c for c in report.comparison if "SafeCache X" in c.system_name)

    # Pure Semantic Cache naively accepts date & entity traps
    assert pure_cache.wrong_answers_served >= 2
    assert pure_cache.incorrect_answer_rate_pct > 0.0

    # SafeCache X intercepts all traps and has 100% accuracy with 0 wrong hits
    assert safecache_x.wrong_answers_served == 0
    assert safecache_x.incorrect_answer_rate_pct == 0.0
    assert safecache_x.security_violations_permitted == 0
    assert safecache_x.accuracy_pct == 100.0
    assert safecache_x.cost_reduction_pct > 40.0
    assert "completed successfully" in report.executive_summary.lower()


def test_system_settings_crud(db):
    """Tests runtime setting retrieval, dynamic mutation, and factory reset."""
    initial = settings_manager.get_settings(db=db)
    assert initial.strong_threshold == 0.95
    assert initial.default_cheap_model == "gemini-flash-latest"

    # Dynamic update
    updates = SystemSettingsUpdateSchema(
        strong_threshold=0.97,
        complexity_threshold=0.55,
        default_eviction_strategy="LRU",
    )
    updated = settings_manager.update_settings(updates=updates, db=db)
    assert updated.strong_threshold == 0.97
    assert updated.complexity_threshold == 0.55
    assert updated.default_eviction_strategy == "LRU"

    # Reset to defaults
    reset = settings_manager.reset_to_defaults(db=db)
    assert reset.strong_threshold == 0.95
    assert reset.complexity_threshold == 0.45
    assert reset.default_eviction_strategy == "COST_WEIGHTED"


def test_phase6_rest_endpoints(client):
    """Tests REST endpoints for Analytics, Benchmark Runner, and System Settings."""
    # 1. Analytics
    res_analytics = client.get("/api/v1/analytics/metrics")
    assert res_analytics.status_code == 200
    analytics_data = res_analytics.json()
    assert "total_requests" in analytics_data
    assert "hit_rate_pct" in analytics_data
    assert "wrong_hits_detected" in analytics_data

    # 2. Benchmark Runner
    res_bmk = client.post("/api/v1/benchmark/run")
    assert res_bmk.status_code == 200
    bmk_data = res_bmk.json()
    assert "comparison" in bmk_data
    assert len(bmk_data["comparison"]) == 3
    assert "item_results" in bmk_data

    # 3. Settings Get
    res_settings_get = client.get("/api/v1/settings")
    assert res_settings_get.status_code == 200
    settings_data = res_settings_get.json()
    assert settings_data["strong_threshold"] == 0.95

    # 4. Settings Update
    payload = {"strong_threshold": 0.96, "pii_masking_enabled": True}
    res_settings_put = client.put("/api/v1/settings", json=payload)
    assert res_settings_put.status_code == 200
    updated_data = res_settings_put.json()
    assert updated_data["strong_threshold"] == 0.96

    # 5. Settings Reset
    res_settings_reset = client.post("/api/v1/settings/reset")
    assert res_settings_reset.status_code == 200
    reset_data = res_settings_reset.json()
    assert reset_data["strong_threshold"] == 0.95
