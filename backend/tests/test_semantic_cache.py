import pytest
from starlette.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal, init_db
from app.models.entities import CacheEntry, CacheAccessLog
from app.services.cache.cache_engine import cache_engine
from app.services.cache.vector_store import vector_store
from app.services.query.processor import query_processor
from app.services.query.embedding import embedding_service
from app.schemas.cache import CandidateTier


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    init_db()
    vector_store.clear()
    session = SessionLocal()
    try:
        session.query(CacheAccessLog).delete()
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


def test_admit_and_search_exact_match(db):
    query = "What is the refund policy for annual enterprise subscriptions?"
    answer = "Annual enterprise subscriptions are eligible for a pro-rated refund within the first 30 days."
    tenant_id = "test-tenant-caching"

    processed = query_processor.process(query)
    emb = embedding_service.get_embedding(processed.normalized_query)

    # Admit entry
    entry = cache_engine.admit_entry(
        db=db,
        query=query,
        normalized_query=processed.normalized_query,
        answer=answer,
        embedding=emb,
        tenant_id=tenant_id,
        trust_status="TRUSTED",
        model_used="unit_test_model",
    )
    assert entry.id is not None
    assert entry.vector_id.startswith("vec_")

    # Search with exact query
    candidates = cache_engine.search_candidates(
        db=db,
        query_embedding=emb,
        tenant_id=tenant_id,
        top_k=3,
    )

    assert len(candidates) >= 1
    top = candidates[0]
    assert top.entry_id == entry.id
    assert top.similarity_score >= 0.95
    assert top.candidate_tier == CandidateTier.STRONG


def test_paraphrased_query_match(db):
    original_query = "How can I rotate my API keys in SafeCache X?"
    answer = "Navigate to System Settings > API Keys, click 'Rotate Key', and update your environment variables."
    tenant_id = "test-tenant-caching"

    processed = query_processor.process(original_query)
    emb = embedding_service.get_embedding(processed.normalized_query)

    cache_engine.admit_entry(
        db=db,
        query=original_query,
        normalized_query=processed.normalized_query,
        answer=answer,
        embedding=emb,
        tenant_id=tenant_id,
    )

    # Paraphrased query
    paraphrase = "What are the steps to rotate API keys in SafeCache?"
    proc_para = query_processor.process(paraphrase)
    emb_para = embedding_service.get_embedding(proc_para.normalized_query)

    candidates = cache_engine.search_candidates(
        db=db,
        query_embedding=emb_para,
        tenant_id=tenant_id,
        top_k=3,
    )

    assert len(candidates) >= 1
    top = candidates[0]
    assert top.similarity_score >= 0.70  # Recognizes high semantic overlap
    assert top.candidate_tier in [CandidateTier.STRONG, CandidateTier.POTENTIAL, CandidateTier.WEAK]


def test_different_query_miss(db):
    tenant_id = "test-tenant-caching"
    unrelated_query = "What is the optimal temperature to bake french macarons?"
    proc = query_processor.process(unrelated_query)
    emb = embedding_service.get_embedding(proc.normalized_query)

    candidates = cache_engine.search_candidates(
        db=db,
        query_embedding=emb,
        tenant_id=tenant_id,
        top_k=3,
    )

    if candidates:
        top = candidates[0]
        # Unrelated query should not be a strong candidate
        assert top.candidate_tier in [CandidateTier.WEAK, CandidateTier.MISS]


def test_tenant_isolation_in_cache(db):
    query = "Internal confidential financial forecast for Q3"
    answer = "Q3 forecast projects $14.5M net revenue."
    processed = query_processor.process(query)
    emb = embedding_service.get_embedding(processed.normalized_query)

    # Store for tenant_alpha
    cache_engine.admit_entry(
        db=db,
        query=query,
        normalized_query=processed.normalized_query,
        answer=answer,
        embedding=emb,
        tenant_id="tenant_alpha",
    )

    # Search as tenant_beta
    beta_candidates = cache_engine.search_candidates(
        db=db,
        query_embedding=emb,
        tenant_id="tenant_beta",
        top_k=5,
    )

    # Must be empty or contain 0 entries from tenant_alpha
    assert all(c.tenant_id == "tenant_beta" for c in beta_candidates)


def test_api_cache_management_endpoints(client):
    tenant = "api-test-tenant"

    # 1. POST /api/v1/cache
    create_payload = {
        "query": "What is the SLA guarantee for uptime?",
        "answer": "SafeCache X guarantees a 99.99% uptime SLA for enterprise clients.",
        "tenant_id": tenant,
        "trust_status": "TRUSTED",
        "trust_score": 1.0,
    }
    create_res = client.post("/api/v1/cache", json=create_payload)
    assert create_res.status_code == 200
    entry_data = create_res.json()
    entry_id = entry_data["id"]
    assert entry_data["query"] == create_payload["query"]

    # 2. GET /api/v1/cache
    list_res = client.get(f"/api/v1/cache?tenant_id={tenant}")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1
    assert any(item["id"] == entry_id for item in list_data["items"])

    # 3. GET /api/v1/cache/{id}
    inspect_res = client.get(f"/api/v1/cache/{entry_id}")
    assert inspect_res.status_code == 200
    assert inspect_res.json()["id"] == entry_id

    # 4. POST /api/v1/query (Live Cache Hit)
    query_payload = {
        "query": "What is the SLA guarantee for uptime?",
        "tenant_id": tenant,
        "bypass_cache": False,
    }
    query_res = client.post("/api/v1/query", json=query_payload)
    assert query_res.status_code == 200
    q_data = query_res.json()
    assert q_data["source"] == "semantic_cache"
    assert q_data["trace"]["cache_hit"] is True
    assert q_data["trace"]["similarity_score"] >= 0.95

    # 5. DELETE /api/v1/cache/{id}
    del_res = client.delete(f"/api/v1/cache/{entry_id}")
    assert del_res.status_code == 200

    # Verify deleted
    get_del = client.get(f"/api/v1/cache/{entry_id}")
    assert get_del.status_code == 404
