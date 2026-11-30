import pytest
from starlette.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal, init_db
from app.models.entities import CacheEntry, VerificationLog, RequestLog
from app.services.cache.cache_engine import cache_engine
from app.services.cache.vector_store import vector_store
from app.services.query.processor import query_processor
from app.services.query.embedding import embedding_service
from app.services.trust.multi_dim_analyzer import multi_dimensional_analyzer
from app.services.trust.tdo import tdo
from app.services.trust.wrong_hit_detector import wrong_hit_detector
from app.schemas.query import TrustDecision


@pytest.fixture(scope="module", autouse=True)
def setup_trust_environment():
    init_db()
    vector_store.clear()
    session = SessionLocal()
    try:
        session.query(VerificationLog).delete()
        session.query(CacheEntry).delete()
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


def test_critical_numerical_mismatch_override(db):
    """
    Module 5 & 6 requirement:
    A query for '2024 fee structure' must NEVER return a cached answer for '2020 fee structure'
    even if raw semantic similarity is > 0.90!
    """
    tenant_id = "test-trust-num"
    cached_query = "What is the complete tuition fee structure for the year 2020?"
    cached_answer = "In 2020, tuition was $10,000 per semester with a 5% technology fee."

    # Seed 2020 entry
    proc_cached = query_processor.process(cached_query)
    emb_cached = embedding_service.get_embedding(proc_cached.normalized_query)
    entry = cache_engine.admit_entry(
        db=db,
        tenant_id=tenant_id,
        query=cached_query,
        normalized_query=proc_cached.normalized_query,
        answer=cached_answer,
        embedding=emb_cached,
        trust_status="TRUSTED",
        trust_score=0.95,
    )

    # Incoming query asks for 2024
    incoming_query = "What is the complete tuition fee structure for the year 2024?"
    proc_incoming = query_processor.process(incoming_query)
    emb_incoming = embedding_service.get_embedding(proc_incoming.normalized_query)

    # Retrieve candidate
    candidates = cache_engine.search_candidates(
        db=db,
        query_embedding=emb_incoming,
        tenant_id=tenant_id,
        top_k=5,
    )
    assert len(candidates) > 0
    candidate = candidates[0]

    # Raw semantic similarity is high because 2024 and 2020 queries share almost identical words
    assert candidate.similarity_score > 0.85

    # Multi-dimensional analysis
    multi_dim = multi_dimensional_analyzer.analyze(proc_incoming, candidate)
    assert any("CRITICAL_NUMERICAL_MISMATCH" in flag for flag in multi_dim.mismatch_flags)
    # The overall score must be penalized below serving threshold
    assert multi_dim.overall_weighted_score < 0.50

    # TDO evaluation must verdict REGENERATE
    decision, reason, _ = tdo.evaluate(proc_incoming, candidate, multi_dim)
    assert decision == TrustDecision.REGENERATE
    assert "critical mismatch" in reason.lower() or "overridden" in reason.lower()


def test_critical_entity_mismatch_override(db):
    """
    Critical entity divergence must trigger REGENERATE despite similar sentence structure.
    """
    tenant_id = "test-trust-entity"
    cached_query = "How to configure PostgreSQL connection pooling?"
    cached_answer = "Configure PostgreSQL pooling with PgBouncer max_client_conn."

    proc_cached = query_processor.process(cached_query)
    emb_cached = embedding_service.get_embedding(proc_cached.normalized_query)
    cache_engine.admit_entry(
        db=db,
        tenant_id=tenant_id,
        query=cached_query,
        normalized_query=proc_cached.normalized_query,
        answer=cached_answer,
        embedding=emb_cached,
    )

    incoming_query = "How to configure MongoDB connection pooling?"
    proc_incoming = query_processor.process(incoming_query)
    emb_incoming = embedding_service.get_embedding(proc_incoming.normalized_query)

    candidates = cache_engine.search_candidates(
        db=db,
        query_embedding=emb_incoming,
        tenant_id=tenant_id,
        top_k=5,
    )
    assert len(candidates) > 0
    candidate = candidates[0]

    multi_dim = multi_dimensional_analyzer.analyze(proc_incoming, candidate)
    assert any("CRITICAL_ENTITY_MISMATCH" in flag for flag in multi_dim.mismatch_flags)

    decision, reason, _ = tdo.evaluate(proc_incoming, candidate, multi_dim)
    assert decision == TrustDecision.REGENERATE


def test_trusted_candidate_serves_valid_cache_hit(db, client):
    """
    Identical/semantically compatible query with matching entities and numericals
    must return SERVE with high trust score.
    """
    tenant_id = "test-trust-serve"
    cached_query = "What is the return window for defective hardware items?"
    cached_answer = "Defective hardware items can be returned within 45 days for full replacement."

    proc_cached = query_processor.process(cached_query)
    emb_cached = embedding_service.get_embedding(proc_cached.normalized_query)
    cache_engine.admit_entry(
        db=db,
        tenant_id=tenant_id,
        query=cached_query,
        normalized_query=proc_cached.normalized_query,
        answer=cached_answer,
        embedding=emb_cached,
        trust_status="TRUSTED",
        trust_score=0.98,
    )

    # Submit query through API Gateway
    response = client.post(
        "/api/v1/query",
        json={
            "query": "What is the return window for defective hardware items?",
            "tenant_id": tenant_id,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "semantic_cache"
    assert data["trace"]["cache_hit"] is True
    assert data["trace"]["tdo_decision"] == "SERVE"
    assert data["trace"]["wrong_cache_candidate_detected"] is False
    assert data["answer"] == cached_answer


def test_quarantined_entry_is_rejected(db):
    """
    A quarantined cache entry must never be served.
    """
    tenant_id = "test-trust-quarantine"
    query = "How to reset user password via admin panel?"
    answer = "Click reset password in admin panel."

    proc = query_processor.process(query)
    emb = embedding_service.get_embedding(proc.normalized_query)
    entry = cache_engine.admit_entry(
        db=db,
        tenant_id=tenant_id,
        query=query,
        normalized_query=proc.normalized_query,
        answer=answer,
        embedding=emb,
        trust_status="QUARANTINED",
    )

    candidates = cache_engine.search_candidates(
        db=db,
        query_embedding=emb,
        tenant_id=tenant_id,
        top_k=1,
    )
    candidate = candidates[0]
    multi_dim = multi_dimensional_analyzer.analyze(proc, candidate)
    decision, reason, _ = tdo.evaluate(proc, candidate, multi_dim)
    assert decision == TrustDecision.QUARANTINE


def test_trust_metrics_and_logs_endpoints(client):
    """
    Verifies /api/v1/trust/metrics and /api/v1/trust/logs endpoints.
    """
    # 1. Check Metrics
    res_metrics = client.get("/api/v1/trust/metrics")
    assert res_metrics.status_code == 200
    metrics_data = res_metrics.json()
    assert "total_candidates_evaluated" in metrics_data
    assert "valid_cache_hits" in metrics_data
    assert "wrong_cache_candidates_detected" in metrics_data
    assert "wrong_cache_detection_rate" in metrics_data

    # 2. Check Logs
    res_logs = client.get("/api/v1/trust/logs?page=1&limit=10")
    assert res_logs.status_code == 200
    logs_data = res_logs.json()
    assert "items" in logs_data
    assert isinstance(logs_data["items"], list)
