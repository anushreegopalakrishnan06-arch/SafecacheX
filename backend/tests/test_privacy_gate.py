import pytest
from app.services.security.privacy_gate import privacy_gate


def test_pii_email_and_phone_masking():
    raw_query = "Contact user at alice.smith@example.com or call +1 (555) 234-5678 for details."
    masked, has_pii, items = privacy_gate.detect_and_mask_pii(raw_query)

    assert has_pii is True
    assert "[EMAIL_REDACTED]" in masked
    assert "[PHONE_REDACTED]" in masked
    assert "alice.smith@example.com" not in masked
    assert len(items) >= 2


def test_pii_api_key_masking():
    raw_query = "My OpenAI key is sk-abcdef1234567890abcdef1234567890 please summarize."
    masked, has_pii, items = privacy_gate.detect_and_mask_pii(raw_query)

    assert has_pii is True
    assert "[API_KEY_REDACTED]" in masked
    assert "sk-" not in masked


def test_clean_query_no_pii():
    raw_query = "What is the capital of France?"
    masked, has_pii, items = privacy_gate.detect_and_mask_pii(raw_query)

    assert has_pii is False
    assert masked == raw_query
    assert len(items) == 0


def test_tenant_boundary_validation():
    # Matching tenants
    assert privacy_gate.validate_tenant_boundary("tenant_a", "tenant_a") is True
    # Cross tenant mismatch
    assert privacy_gate.validate_tenant_boundary("tenant_a", "tenant_b") is False
    # Missing tenant
    assert privacy_gate.validate_tenant_boundary("", "tenant_b") is False
