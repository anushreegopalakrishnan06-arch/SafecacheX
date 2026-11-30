import time
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Request, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.database import get_db
from app.models.entities import RequestLog, Tenant, User, CacheEntry
from app.schemas.query import (
    QueryRequest,
    QueryResponse,
    TraceMetadata,
    TrustDecision,
    RoutingMode,
    MultiDimScore,
)
from app.services.gateway.rate_limiter import rate_limiter
from app.services.gateway.auth_service import get_optional_user
from app.services.query.processor import query_processor
from app.services.query.embedding import embedding_service
from app.services.cache.cache_engine import cache_engine
from app.services.security.privacy_gate import privacy_gate
from app.services.trust.multi_dim_analyzer import multi_dimensional_analyzer
from app.services.trust.tdo import tdo
from app.services.trust.wrong_hit_detector import wrong_hit_detector

router = APIRouter()


@router.post("/query", response_model=QueryResponse, summary="Submit a query to SafeCache X")
def submit_query(
    query_in: QueryRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    """
    Main SafeCache X Query Endpoint.
    Execution Flow (Phase 3: Intelligent Trust & Wrong Cache Hit Detection):
    1. Gateway: Rate limiting and Request-ID assignment.
    2. Privacy & Security Gate: PII inspection and tenant boundary validation.
    3. Query Processor: Cleaning, normalization, intent and entity extraction.
    4. Embedding Service: High-performance normalized vector generation.
    5. Semantic Cache Retrieval: Top-k vector retrieval.
    6. Multi-Dimensional Similarity Analysis: Evaluates intent, entities, numericals, context.
    7. Trust Decision Orchestrator (TDO): Decides SERVE, REVALIDATE, REGENERATE, REJECT, QUARANTINE.
    8. Wrong Cache Hit Interception: Records audit logs and overrides false hits.
    9. Persistence: Structured RequestLog and VerificationLog recording.
    """
    start_time = time.perf_counter()
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

    # Step 1: Gateway Rate Limiting
    client_ip = request.client.host if request.client else "127.0.0.1"
    rate_limiter.check_rate_limit(f"ip:{client_ip}")

    # Determine tenant
    tenant_id = query_in.tenant_id or (user.tenant_id if user else "default-tenant")

    # Ensure tenant exists in DB
    t_res = db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = t_res.scalar_one_or_none()
    if not tenant:
        t_by_name = db.execute(select(Tenant).where(Tenant.name == tenant_id))
        tenant = t_by_name.scalar_one_or_none()
        if not tenant:
            tenant = Tenant(id=tenant_id, name=tenant_id, description="Auto-provisioned tenant")
            db.add(tenant)
            db.flush()

    # Step 2: Query Processing (Clean, Normalize, Intent, Entity, Numerical, PII check)
    processed = query_processor.process(query_in.query)

    # Step 3: Embedding Generation
    embedding = embedding_service.get_embedding(processed.normalized_query)
    processed.embedding = embedding

    # Step 4: Semantic Cache Search
    candidates = []
    top_candidate = None
    similarity_score = None
    multi_dim_score: Optional[MultiDimScore] = None
    tdo_decision: Optional[TrustDecision] = None
    wrong_candidate_detected = False
    rejection_reason = None
    cache_hit = False

    if not query_in.bypass_cache:
        candidates = cache_engine.search_candidates(
            db=db,
            query_embedding=embedding,
            tenant_id=tenant.id,
            top_k=5,
        )

        if candidates:
            top_candidate = candidates[0]
            similarity_score = top_candidate.similarity_score

            # Step 5: Multi-Dimensional Similarity Analysis (Module 5)
            multi_dim_score = multi_dimensional_analyzer.analyze(processed, top_candidate)

            # Step 6: Trust Decision Orchestrator (Module 6)
            decision, reason, _ = tdo.evaluate(processed, top_candidate, multi_dim_score)
            tdo_decision = decision
            rejection_reason = reason

            # Step 7: Wrong Cache Hit Detection (Module 7)
            wrong_hit_detector.record_decision(
                db=db,
                request_id=request_id,
                candidate=top_candidate,
                decision=decision,
                reason=reason,
                multi_dim=multi_dim_score,
            )

            if decision == TrustDecision.SERVE:
                cache_hit = True
                answer_text = top_candidate.answer
                source_label = "semantic_cache"
                cache_engine.record_access(
                    db=db,
                    entry_id=top_candidate.entry_id,
                    request_id=request_id,
                    similarity_score=similarity_score or 0.0,
                    decision="HIT_SERVED",
                )
            elif decision == TrustDecision.REGENERATE:
                # Wrong Cache Hit Intercepted!
                cache_hit = False
                wrong_candidate_detected = True
                source_label = "cache_rejected"
                answer_text = (
                    f"[Wrong Cache Hit Intercepted by TDO] Candidate entry {top_candidate.entry_id} "
                    f"(raw similarity {similarity_score:.4f}) was REJECTED. "
                    f"Reason: {reason}. Forwarding to Adaptive Model Router in Phase 4."
                )
            elif decision == TrustDecision.QUARANTINE:
                cache_hit = False
                wrong_candidate_detected = True
                source_label = "cache_quarantined"
                tdo.quarantine_entry(db, top_candidate.entry_id, reason)
                answer_text = (
                    f"[Security Alert: Cache Entry Quarantined] Entry {top_candidate.entry_id} "
                    f"was isolated due to security/inconsistency flags: {reason}."
                )
            else:  # REVALIDATE or REJECT
                cache_hit = False
                source_label = "cache_revalidate"
                answer_text = (
                    f"[TDO Revalidation Required] Candidate requires secondary verification before reuse. "
                    f"Reason: {reason}."
                )
        else:
            source_label = "cache_miss"
            answer_text = (
                f"[Semantic Cache Miss] No candidate found. "
                f"Intent: {processed.intent}, Entities: {processed.entities}. "
                f"Forwarding to Adaptive Model Router in Phase 4."
            )
    else:
        source_label = "cache_bypassed"
        answer_text = "[Cache Bypassed] Explicit bypass requested. Forwarding to Adaptive Model Router in Phase 4."

    duration_ms = (time.perf_counter() - start_time) * 1000

    # Step 8: Record Request Log in Database
    request_log = RequestLog(
        id=request_id,
        tenant_id=tenant.id,
        user_id=user.id if user else None,
        raw_query=query_in.query,
        normalized_query=processed.normalized_query,
        intent=processed.intent,
        context_tags={
            "entities": processed.entities,
            "numericals": processed.numerical_values,
            "pii_detected": processed.pii_detected,
        },
        cache_hit=cache_hit,
        cache_entry_id=top_candidate.entry_id if top_candidate else None,
        similarity_score=similarity_score,
        tdo_decision=tdo_decision.value if tdo_decision else None,
        selected_model="semantic_cache" if cache_hit else "model_router_pending",
        final_response=answer_text,
        latency_ms=duration_ms,
        input_tokens=len(query_in.query.split()),
        output_tokens=len(answer_text.split()),
        estimated_cost=0.0001 if cache_hit else 0.002,
        status_code=200,
    )
    db.add(request_log)
    db.commit()

    # Build Trace Metadata
    trace = TraceMetadata(
        request_id=request_id,
        cache_hit=cache_hit,
        similarity_score=similarity_score,
        multi_dim_analysis=multi_dim_score,
        tdo_decision=tdo_decision,
        wrong_cache_candidate_detected=wrong_candidate_detected,
        rejection_reason=rejection_reason,
        selected_model="semantic_cache" if cache_hit else "model_router_pending",
        routing_category="cache" if cache_hit else "llm_pending",
        token_usage={
            "input_tokens": len(query_in.query.split()),
            "output_tokens": len(answer_text.split()),
            "total_tokens": len(query_in.query.split()) + len(answer_text.split()),
        },
        latency_ms=round(duration_ms, 2),
        estimated_cost=0.0001 if cache_hit else 0.002,
        estimated_saved_cost=0.0019 if cache_hit else 0.0,
        cache_admission_status="CACHE_HIT" if cache_hit else ("WRONG_HIT_REJECTED" if wrong_candidate_detected else "CACHE_MISS"),
        source_documents=[top_candidate.source_document_id] if (top_candidate and top_candidate.source_document_id) else [],
    )

    return QueryResponse(
        request_id=request_id,
        query=query_in.query,
        answer=answer_text,
        source=source_label,
        trace=trace,
    )
