import datetime
import uuid
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    JSON,
    Index,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    cache_entries = relationship("CacheEntry", back_populates="tenant", cascade="all, delete-orphan")
    source_documents = relationship("SourceDocument", back_populates="tenant", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="member")  # admin, member, readonly
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    tenant = relationship("Tenant", back_populates="users")
    requests = relationship("RequestLog", back_populates="user")


class RequestLog(Base):
    __tablename__ = "requests"

    id = Column(String(36), primary_key=True, default=generate_uuid)  # Unique request ID
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    
    raw_query = Column(Text, nullable=False)
    normalized_query = Column(Text, nullable=False)
    intent = Column(String(100), nullable=True)
    context_tags = Column(JSON, nullable=True)  # List of extracted tags / entities
    
    # Execution outcome
    cache_hit = Column(Boolean, default=False)
    cache_entry_id = Column(String(36), ForeignKey("cache_entries.id"), nullable=True)
    similarity_score = Column(Float, nullable=True)
    tdo_decision = Column(String(50), nullable=True)  # SERVE, REVALIDATE, REGENERATE, REJECT, QUARANTINE
    
    selected_model = Column(String(100), nullable=True)
    final_response = Column(Text, nullable=True)
    
    # Latency & Tokens & Cost
    latency_ms = Column(Float, default=0.0)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    estimated_cost = Column(Float, default=0.0)
    status_code = Column(Integer, default=200)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    user = relationship("User", back_populates="requests")
    cache_entry = relationship("CacheEntry", back_populates="requests")


class CacheEntry(Base):
    __tablename__ = "cache_entries"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    source_document_id = Column(String(36), ForeignKey("source_documents.id"), nullable=True, index=True)
    
    query = Column(Text, nullable=False)
    normalized_query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    
    # Chroma / Vector DB reference ID
    vector_id = Column(String(100), nullable=False, index=True)
    
    # Document grounding & versioning
    document_version = Column(Integer, default=1)
    document_hash = Column(String(64), nullable=True)
    
    # Trust & Status
    trust_status = Column(String(50), default="TRUSTED")  # TRUSTED, REVALIDATE, QUARANTINED, REJECTED
    trust_score = Column(Float, default=1.0)
    
    # Model provenance
    model_used = Column(String(100), nullable=True)
    generation_cost = Column(Float, default=0.0)
    
    # Lifecycle
    access_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime, default=datetime.datetime.utcnow)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)

    tenant = relationship("Tenant", back_populates="cache_entries")
    source_document = relationship("SourceDocument", back_populates="cache_entries")
    requests = relationship("RequestLog", back_populates="cache_entry")
    access_logs = relationship("CacheAccessLog", back_populates="cache_entry", cascade="all, delete-orphan")
    verification_logs = relationship("VerificationLog", back_populates="cache_entry", cascade="all, delete-orphan")


class CacheAccessLog(Base):
    __tablename__ = "cache_access_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    cache_entry_id = Column(String(36), ForeignKey("cache_entries.id"), nullable=False, index=True)
    request_id = Column(String(36), nullable=False, index=True)
    similarity_score = Column(Float, nullable=False)
    decision = Column(String(50), nullable=False)  # HIT_SERVED, REVALIDATED, REJECTED_MISMATCH
    accessed_at = Column(DateTime, default=datetime.datetime.utcnow)

    cache_entry = relationship("CacheEntry", back_populates="access_logs")


class VerificationLog(Base):
    __tablename__ = "verification_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    cache_entry_id = Column(String(36), ForeignKey("cache_entries.id"), nullable=True, index=True)
    request_id = Column(String(36), nullable=True, index=True)
    
    verification_type = Column(String(50), nullable=False)  # NLI, DETERMINISTIC, FRESHNESS, GROUNDING
    verdict = Column(String(50), nullable=False)  # PASS, PARTIAL, FAIL, QUARANTINE
    confidence_score = Column(Float, default=1.0)
    
    claims_extracted = Column(JSON, nullable=True)
    discrepancies = Column(JSON, nullable=True)
    details = Column(Text, nullable=True)
    
    verification_cost = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    cache_entry = relationship("CacheEntry", back_populates="verification_logs")


class SourceDocument(Base):
    __tablename__ = "source_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # pdf, txt
    file_size_bytes = Column(Integer, default=0)
    content_hash = Column(String(64), nullable=False)  # SHA-256
    current_version = Column(Integer, default=1)
    
    chunk_count = Column(Integer, default=0)
    status = Column(String(50), default="INDEXED")  # PENDING, INDEXED, OUTDATED, FAILED
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)

    tenant = relationship("Tenant", back_populates="source_documents")
    versions = relationship("DocumentVersion", back_populates="document", cascade="all, delete-orphan")
    cache_entries = relationship("CacheEntry", back_populates="source_document")


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("source_documents.id"), nullable=False, index=True)
    
    version_number = Column(Integer, nullable=False)
    content_hash = Column(String(64), nullable=False)
    changelog = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    document = relationship("SourceDocument", back_populates="versions")


class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    model_name = Column(String(100), nullable=False, unique=True)
    provider = Column(String(50), nullable=False)  # google, openai, groq, ollama
    category = Column(String(50), nullable=False)  # cheap, powerful, local
    
    cost_per_1k_input_tokens = Column(Float, default=0.0)
    cost_per_1k_output_tokens = Column(Float, default=0.0)
    max_tokens = Column(Integer, default=4096)
    
    is_available = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=1)
    capabilities = Column(JSON, nullable=True)  # ["reasoning", "summarization", "coding"]
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class ModelExecutionLog(Base):
    __tablename__ = "model_execution_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    request_id = Column(String(36), nullable=False, index=True)
    model_name = Column(String(100), nullable=False)
    
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    execution_time_ms = Column(Float, default=0.0)
    cost = Column(Float, default=0.0)
    
    status = Column(String(50), default="SUCCESS")  # SUCCESS, FALLBACK, FAILED
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class CostRecord(Base):
    __tablename__ = "cost_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    request_id = Column(String(36), nullable=False, index=True)
    tenant_id = Column(String(36), nullable=False, index=True)
    
    # Broken down operational costs
    llm_cost = Column(Float, default=0.0)
    embedding_cost = Column(Float, default=0.0)
    vector_retrieval_cost = Column(Float, default=0.0)
    verification_cost = Column(Float, default=0.0)
    storage_cost = Column(Float, default=0.0)
    total_operational_cost = Column(Float, default=0.0)
    
    # Counterfactual estimated cost if no cache was used
    counterfactual_cost = Column(Float, default=0.0)
    savings = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class SecurityEvent(Base):
    __tablename__ = "security_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(36), nullable=True, index=True)
    request_id = Column(String(36), nullable=True, index=True)
    
    event_type = Column(String(100), nullable=False)  # PROMPT_INJECTION, CACHE_POISONING, PII_LEAK_ATTEMPT, CROSS_TENANT_ACCESS
    severity = Column(String(50), default="HIGH")  # LOW, MEDIUM, HIGH, CRITICAL
    
    detected_payload = Column(Text, nullable=True)
    action_taken = Column(String(100), default="BLOCKED")  # BLOCKED, QUARANTINED, SANITIZED
    details = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class BackgroundJob(Base):
    __tablename__ = "background_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_type = Column(String(100), nullable=False)  # CACHE_REVALIDATION, FRESHNESS_SYNC, EVICTION
    status = Column(String(50), default="PENDING")  # PENDING, RUNNING, COMPLETED, FAILED
    
    items_processed = Column(Integer, default=0)
    items_updated = Column(Integer, default=0)
    execution_cost = Column(Float, default=0.0)
    
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_log = Column(Text, nullable=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    key = Column(String(100), nullable=False, unique=True, index=True)
    value = Column(JSON, nullable=False)
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)


class WorkspaceCredential(Base):
    __tablename__ = "workspace_credentials"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(100), ForeignKey("tenants.id"), nullable=False, unique=True, index=True)
    api_key = Column(String(128), nullable=False, unique=True, index=True)
    widget_key = Column(String(128), nullable=False, unique=True, index=True)
    allowed_origins = Column(String(500), default="")
    require_api_key = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    rotated_at = Column(DateTime, default=datetime.datetime.utcnow)
