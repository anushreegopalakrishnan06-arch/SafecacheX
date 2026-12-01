import pytest
from starlette.testclient import TestClient
from app.main import app
from app.core.database import init_db, SessionLocal
from app.models.entities import CacheEntry
from app.services.cache.vector_store import vector_store


@pytest.fixture(scope="session", autouse=True)
def initialize_database():
    """Initializes tables once before running API tests and cleans test-tenant-1 cache."""
    init_db()
    db = SessionLocal()
    try:
        entries = db.query(CacheEntry).filter(CacheEntry.tenant_id == "test-tenant-1").all()
        for entry in entries:
            vector_store.delete(entry.vector_id)
        db.query(CacheEntry).filter(CacheEntry.tenant_id == "test-tenant-1").delete()
        db.commit()
    finally:
        db.close()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
    assert data["service"] == "SafeCache X"
    assert "thresholds" in data
    assert response.headers.get("X-Request-ID") is not None
    assert response.headers.get("X-Process-Time-Ms") is not None


def test_auth_registration_and_login(client):
    # Register
    reg_payload = {
        "email": "engineer_test@safecache.io",
        "password": "SecurePassword123!",
        "tenant_name": "acme-corp",
        "role": "admin"
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code in [200, 400]

    # Login
    login_payload = {
        "email": "engineer_test@safecache.io",
        "password": "SecurePassword123!"
    }
    login_res = client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200
    token_data = login_res.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
    assert token_data["user"]["email"] == "engineer_test@safecache.io"


def test_query_pipeline_execution(client):
    payload = {
        "query": "What are the caching retention rules for tenant acme in 2024?",
        "tenant_id": "test-tenant-1",
        "routing_mode": "auto"
    }
    res = client.post("/api/v1/query", json=payload)
    assert res.status_code == 200
    data = res.json()
    
    assert "request_id" in data
    assert "trace" in data
    trace = data["trace"]
    assert trace["request_id"] == data["request_id"]
    assert trace["cache_hit"] is False
    assert trace["latency_ms"] >= 0
    assert trace["token_usage"]["total_tokens"] > 0
    assert data["source"] in ["cache_miss", "semantic_cache", "foundation_pipeline"] or data["source"].startswith("llm_")


def test_chatbot_integration_endpoints(client):
    # 1. OpenAI-compatible chat/completions gateway
    chat_res = client.post(
        "/api/v1/chat/completions",
        headers={"X-Tenant-ID": "test-tenant-1"},
        json={
            "model": "auto",
            "messages": [{"role": "user", "content": "Hello bot"}],
        },
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["object"] == "chat.completion"
    assert len(chat_data["choices"]) == 1
    assert chat_data["choices"][0]["message"]["role"] == "assistant"
    assert chat_data["safecache_trace"]["tenant_id"] == "test-tenant-1"

    # 2. Embeddable website widget script
    widget_res = client.get("/api/v1/widget.js?tenant=hospital&title=HospitalBot")
    assert widget_res.status_code == 200
    assert "application/javascript" in widget_res.headers.get("content-type", "")
    assert "hospital" in widget_res.text
    assert "/api/v1/query" in widget_res.text


def test_workspace_api_key_and_origin_enforcement(client):
    import io

    # Provision and lock tenant-a + tenant-b credentials
    cred_a = client.get("/api/v1/connect/credentials/test-sec-a").json()
    cred_b = client.get("/api/v1/connect/credentials/test-sec-b").json()
    assert cred_a["api_key"].startswith("scx_live_")
    assert cred_a["widget_key"].startswith("scx_pub_")

    lock_res = client.put(
        "/api/v1/connect/credentials/test-sec-a",
        json={"require_api_key": True, "allowed_origins": "https://trusted.example.com"},
    )
    assert lock_res.status_code == 200
    assert lock_res.json()["require_api_key"] is True

    # Missing key -> 401
    unauth = client.post("/api/v1/query", json={"query": "Hi", "tenant_id": "test-sec-a"})
    assert unauth.status_code == 401

    # Cross-tenant key -> 403
    wrong_tenant = client.post(
        "/api/v1/query",
        headers={"X-API-Key": cred_b["api_key"]},
        json={"query": "Hi", "tenant_id": "test-sec-a"},
    )
    assert wrong_tenant.status_code == 403

    # Valid secret key via OpenAI Bearer -> 200
    ok_chat = client.post(
        "/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {cred_a['api_key']}", "X-Tenant-ID": "test-sec-a"},
        json={"model": "auto", "messages": [{"role": "user", "content": "Hi"}]},
    )
    assert ok_chat.status_code == 200

    # Widget key with disallowed origin -> 403; with allowed origin -> 200
    bad_origin = client.post(
        "/api/v1/query",
        headers={"X-Widget-Key": cred_a["widget_key"], "Origin": "https://evil.example.com"},
        json={"query": "Hi", "tenant_id": "test-sec-a"},
    )
    assert bad_origin.status_code == 403

    ok_origin = client.post(
        "/api/v1/query",
        headers={"X-Widget-Key": cred_a["widget_key"], "Origin": "https://trusted.example.com"},
        json={"query": "Hi", "tenant_id": "test-sec-a"},
    )
    assert ok_origin.status_code == 200

    # Public widget key cannot upload documents -> 403
    upload_with_widget = client.post(
        "/api/v1/knowledge/upload",
        headers={"X-Widget-Key": cred_a["widget_key"], "Origin": "https://trusted.example.com"},
        data={"tenant_id": "test-sec-a"},
        files={"file": ("doc.txt", io.BytesIO(b"secret policy text"), "text/plain")},
    )
    assert upload_with_widget.status_code == 403

    # Key rotation invalidates previous secret key
    rotated = client.post("/api/v1/connect/credentials/test-sec-a/rotate").json()
    assert rotated["api_key"] != cred_a["api_key"]
    old_key_req = client.post(
        "/api/v1/query",
        headers={"X-API-Key": cred_a["api_key"]},
        json={"query": "Hi", "tenant_id": "test-sec-a"},
    )
    assert old_key_req.status_code == 401


def test_admin_auth_lockdown_and_setup(client, monkeypatch):
    import io
    from app.core.config import settings
    from app.models.entities import User

    monkeypatch.setattr(settings, "REQUIRE_ADMIN_AUTH", True)

    # Clear any existing admin accounts in test DB so setup runs cleanly
    db = SessionLocal()
    try:
        db.query(User).filter(User.role == "admin").delete()
        db.commit()
    finally:
        db.close()

    # 1. Public status reports auth required & no admin yet
    st1 = client.get("/api/v1/auth/status").json()
    assert st1["admin_auth_required"] is True
    assert st1["has_admin"] is False

    # 2. Public registration cannot self-escalate to admin
    member_res = client.post(
        "/api/v1/auth/register",
        json={"email": "attacker@safecache.io", "password": "Password123!", "role": "admin"},
    )
    assert member_res.status_code == 200
    assert member_res.json()["user"]["role"] == "member"
    member_token = member_res.json()["access_token"]

    # 3. Setup creates first admin once, then blocks a second setup call
    setup_res = client.post(
        "/api/v1/auth/setup",
        json={"email": "root_admin@safecache.io", "password": "StrongAdminPassword123!"},
    )
    assert setup_res.status_code == 200
    assert setup_res.json()["user"]["role"] == "admin"
    admin_token = setup_res.json()["access_token"]

    second_setup = client.post(
        "/api/v1/auth/setup",
        json={"email": "rogue_admin@safecache.io", "password": "AnotherPassword123!"},
    )
    assert second_setup.status_code == 403

    # 4. Anonymous access to sensitive admin routes is blocked (401)
    for path in (
        "/api/v1/settings",
        "/api/v1/connect/credentials/hospital",
        "/api/v1/cache",
        "/api/v1/tenants",
        "/api/v1/trust/metrics",
        "/api/v1/knowledge/documents",
    ):
        assert client.get(path).status_code == 401

    anon_upload = client.post(
        "/api/v1/knowledge/upload",
        data={"tenant_id": "hospital"},
        files={"file": ("hack.txt", io.BytesIO(b"poison"), "text/plain")},
    )
    assert anon_upload.status_code == 401

    # 5. Member JWT cannot access admin routes (403)
    assert (
        client.get("/api/v1/settings", headers={"Authorization": f"Bearer {member_token}"}).status_code
        == 403
    )

    # 6. Admin JWT grants full dashboard access (200)
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}
    assert client.get("/api/v1/settings", headers=admin_hdr).status_code == 200
    creds = client.get("/api/v1/connect/credentials/test-admin-ws", headers=admin_hdr)
    assert creds.status_code == 200
    secret_key = creds.json()["api_key"]

    # 7. Workspace Secret X-API-Key authorizes CI document upload cleanly without admin JWT
    ci_upload = client.post(
        "/api/v1/knowledge/upload",
        headers={"X-API-Key": secret_key},
        data={"tenant_id": "test-admin-ws"},
        files={"file": ("policy.txt", io.BytesIO(b"CI uploaded policy details."), "text/plain")},
    )
    assert ci_upload.status_code == 200
