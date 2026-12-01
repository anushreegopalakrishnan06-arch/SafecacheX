import io
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, init_db
from app.models.entities import CacheEntry, SourceDocument, DocumentVersion, ModelRegistry
from app.services.cache.vector_store import vector_store
from app.services.rag.knowledge_store import knowledge_store
from app.services.router.model_router import model_router
from app.services.llm.validator import answer_validator
from app.services.cache.admission_engine import cache_admission_engine
from app.services.query.processor import query_processor
from app.schemas.router import ModelCategory


@pytest.fixture(scope="module", autouse=True)
def setup_phase4():
    init_db()
    vector_store.clear()
    knowledge_store.clear()
    session = SessionLocal()
    try:
        session.query(CacheEntry).delete()
        session.query(DocumentVersion).delete()
        session.query(SourceDocument).delete()
        model_router.init_registry(session)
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


def test_model_router_complexity_routing(db):
    """
    Module 8 requirement:
    - Low complexity queries must route to CHEAP LLM.
    - Deep reasoning / comparative queries must route to POWERFUL LLM.
    """
    # Simple query
    simple_q = query_processor.process("What is the capital of France?")
    decision_simple = model_router.route_query(db, simple_q)
    assert decision_simple.category == ModelCategory.CHEAP
    assert decision_simple.complexity_score < 0.55
    assert "flash" in decision_simple.selected_model.lower()

    # Complex analytical query
    complex_text = (
        "Compare and contrast PostgreSQL vs DynamoDB trade-offs. "
        "Provide a step-by-step architectural analysis of ACID transactions and partition keys."
    )
    complex_q = query_processor.process(complex_text)
    decision_complex = model_router.route_query(db, complex_q)
    assert decision_complex.category == ModelCategory.POWERFUL
    assert decision_complex.complexity_score >= 0.55
    assert "pro" in decision_complex.selected_model.lower()

    # Manual forced model override
    manual_decision = model_router.route_query(
        db, simple_q, routing_mode="manual", forced_model="gemini-1.5-pro"
    )
    assert manual_decision.selected_model == "gemini-1.5-pro"


def test_knowledge_store_ingestion_and_versioning(db):
    """
    Module 9 requirement:
    - Text ingestion, semantic chunking, and automatic document versioning.
    """
    tenant_id = "test-phase4-rag"
    filename = "enterprise_benefits.txt"
    content_v1 = b"Acme Corp Employee Benefits Policy: Employees receive 25 days paid time off annually."

    # 1. Ingest v1
    doc = knowledge_store.ingest_document(
        db=db,
        tenant_id=tenant_id,
        filename=filename,
        content_bytes=content_v1,
        file_type="txt",
    )
    assert doc.current_version == 1
    assert doc.chunk_count > 0

    # 2. Retrieve context for related query
    emb = [0.1] * 384
    from app.services.query.embedding import embedding_service
    emb = embedding_service.get_embedding("How many PTO days do employees receive?")
    chunks = knowledge_store.retrieve_context(emb, tenant_id=tenant_id, top_k=2)
    assert len(chunks) > 0
    assert "25 days" in chunks[0].content
    assert chunks[0].document_title == filename
    assert chunks[0].document_version == 1

    # 3. Update document with modified policy (v2)
    content_v2 = b"Acme Corp Employee Benefits Policy: Employees receive 30 days paid time off annually."
    doc_v2 = knowledge_store.ingest_document(
        db=db,
        tenant_id=tenant_id,
        filename=filename,
        content_bytes=content_v2,
        file_type="txt",
    )
    assert doc_v2.current_version == 2


def test_answer_validator_faithfulness_and_hallucination(db):
    """
    Module 11 requirement:
    - Detect unsupported claims or numbers not present in source context.
    """
    from app.schemas.rag import ChunkRetrievalResult

    chunk = ChunkRetrievalResult(
        chunk_id="chk_1",
        document_id="doc_123",
        document_title="aws_pricing.txt",
        document_version=1,
        document_hash="abc",
        content="EC2 t3.micro instances cost $0.0104 per hour on US-East-1 with 1GB RAM.",
        similarity_score=0.92,
    )

    # 1. Faithful answer
    faithful_ans = "According to aws_pricing.txt, EC2 t3.micro instances cost $0.0104 per hour with 1GB RAM."
    eval_faithful = answer_validator.validate("What is the hourly cost of t3.micro?", faithful_ans, [chunk])
    assert eval_faithful.is_grounded is True
    assert eval_faithful.verdict == "FAITHFUL"
    assert eval_faithful.grounding_score >= 0.70

    # 2. Hallucinated answer (invented $0.0999 and 16GB)
    hallucinated_ans = "EC2 t3.micro costs $0.0999 per hour with 16GB RAM."
    eval_hallucinated = answer_validator.validate("What is the hourly cost of t3.micro?", hallucinated_ans, [chunk])
    assert eval_hallucinated.is_grounded is False
    assert eval_hallucinated.verdict in ["HALLUCINATED", "PARTIAL"]
    assert any("Unverified number" in claim for claim in eval_hallucinated.unsupported_claims)


def test_cache_admission_engine_policy(db):
    """
    Module 12 requirement:
    - Admits grounded answers and rejects hallucinated/trivial answers.
    """
    from app.schemas.rag import GroundingEvaluation
    from app.schemas.router import RoutingDecision

    routing = RoutingDecision(
        selected_model="gemini-1.5-flash",
        category=ModelCategory.CHEAP,
        provider="google",
        reason="Cost optimized",
        complexity_score=0.2,
        estimated_cost=0.0001,
    )

    # 1. Valid Grounded response -> Should be admitted
    valid_grounding = GroundingEvaluation(
        is_grounded=True,
        grounding_score=0.95,
        verdict="FAITHFUL",
        reason="Supported by docs",
    )
    admitted, entry, reason = cache_admission_engine.evaluate_and_admit(
        db=db,
        query="What is the support SLA for Platinum tier?",
        answer="Platinum tier accounts receive 24/7 dedicated support with a 15-minute SLA guarantee.",
        grounding=valid_grounding,
        context_chunks=[],
        routing=routing,
        tenant_id="test-phase4-admit",
    )
    assert admitted is True
    assert entry is not None
    assert entry.trust_status == "TRUSTED"

    # 2. Hallucinated response -> Must be REJECTED from cache admission
    bad_grounding = GroundingEvaluation(
        is_grounded=False,
        grounding_score=0.35,
        verdict="HALLUCINATED",
        reason="Numbers contradicted source documentation",
    )
    admitted_bad, entry_bad, reason_bad = cache_admission_engine.evaluate_and_admit(
        db=db,
        query="What is the support SLA for Free tier?",
        answer="Free tier receives 1-minute phone support.",
        grounding=bad_grounding,
        context_chunks=[],
        routing=routing,
        tenant_id="test-phase4-admit",
    )
    assert admitted_bad is False
    assert entry_bad is None
    assert "REJECTED" in reason_bad


def test_full_query_pipeline_cache_miss_admission_and_hit(client):
    """
    End-to-End integration test:
    1. First query is a cache miss -> Routes to LLM -> Validates -> Admits to cache.
    2. Second identical query -> Served from Semantic Cache (Cache Hit)!
    """
    tenant_id = "test-phase4-e2e"
    query_text = "What is the recommended garbage collection tuning for high throughput JVMs?"

    # Ingest domain knowledge so E2E grounding validates deterministically offline or online
    jvm_doc = io.BytesIO(
        b"JVM Performance Guide: For high throughput JVMs, use G1GC or ParallelGC with -XX:MaxGCPauseMillis=200."
    )
    upload_res = client.post(
        "/api/v1/knowledge/upload",
        data={"tenant_id": tenant_id},
        files={"file": ("jvm_tuning.txt", jvm_doc, "text/plain")},
    )
    assert upload_res.status_code == 200

    # First request: Cache Miss -> LLM Generator -> Admitted to Cache
    res1 = client.post(
        "/api/v1/query",
        json={"query": query_text, "tenant_id": tenant_id},
    )
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["trace"]["cache_hit"] is False
    assert data1["trace"]["selected_model"] is not None
    assert "llm" in data1["source"]
    assert data1["trace"]["cache_admission_status"] in ["ADMITTED", "CACHE_HIT"]

    # Second request: Should now be a CACHE HIT!
    res2 = client.post(
        "/api/v1/query",
        json={"query": query_text, "tenant_id": tenant_id},
    )
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["trace"]["cache_hit"] is True
    assert data2["source"] == "semantic_cache"
    assert data2["trace"]["tdo_decision"] == "SERVE"


def test_router_and_knowledge_endpoints(client):
    """
    Tests REST APIs for Model Router and Knowledge Base.
    """
    # 1. Router models
    res_models = client.get("/api/v1/router/models")
    assert res_models.status_code == 200
    models_data = res_models.json()
    assert len(models_data) >= 3

    # 2. Router preview with complex analytical query
    res_prev = client.post(
        "/api/v1/router/preview?query=Compare+and+contrast+React+vs+Vue+architectural+trade-offs+with+step-by-step+analysis"
    )
    assert res_prev.status_code == 200
    prev_data = res_prev.json()
    assert prev_data["category"] == "powerful"

    # 3. Knowledge upload
    dummy_file = io.BytesIO(b"Data Privacy Policy: All tenant data is encrypted at rest using AES-256-GCM.")
    res_upload = client.post(
        "/api/v1/knowledge/upload",
        data={"tenant_id": "test-api-tenant"},
        files={"file": ("privacy_policy.txt", dummy_file, "text/plain")},
    )
    assert res_upload.status_code == 200
    upload_data = res_upload.json()
    assert upload_data["title"] == "privacy_policy.txt"
    assert upload_data["current_version"] == 1


def test_readable_fallback_answer_synthesis():
    """
    Ensures grounded fallback answers extract only the relevant section in a clean user-readable format
    without dumping raw filenames or unrelated document sections.
    """
    from app.services.llm.generator import llm_generator
    from app.schemas.rag import ChunkRetrievalResult
    from app.schemas.router import RoutingDecision

    chunk = ChunkRetrievalResult(
        chunk_id="chk_hosp_1",
        document_id="doc_hosp",
        document_title="hospital_policy_2025.txt",
        document_version=1,
        document_hash="hash1",
        content=(
            "1. EMERGENCY & OPD HOURS: Emergency operates 24/7. "
            "2. CONSULTATION & REGISTRATION FEES (2025): "
            "- General Physician OPD consultation fee is $50 (or INR 800). "
            "- Specialist consultation fee is $100 (or INR 1,500)."
        ),
        similarity_score=0.91,
    )
    routing = RoutingDecision(
        selected_model="gemini-1.5-flash",
        category=ModelCategory.CHEAP,
        provider="google",
        reason="Test",
        complexity_score=0.2,
        estimated_cost=0.0001,
    )

    ans = llm_generator._generate_fallback("What is the consultation fee in 2025?", [chunk], routing)
    assert "hospital_policy_2025.txt" not in ans
    assert "Based on verified source documentation" not in ans
    assert "EMERGENCY & OPD HOURS" not in ans
    assert "$50" in ans
    assert "\n• " in ans
