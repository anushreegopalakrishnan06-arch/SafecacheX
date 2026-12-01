import time
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Request, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.database import get_db
from app.models.entities import RequestLog, Tenant, User, CacheEntry, CostRecord
from app.services.config.settings_manager import settings_manager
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
from app.services.gateway.workspace_auth import verify_workspace_access
from app.services.query.processor import query_processor
from app.services.query.embedding import embedding_service
from app.services.cache.cache_engine import cache_engine
from app.services.security.privacy_gate import privacy_gate
from app.services.trust.multi_dim_analyzer import multi_dimensional_analyzer
from app.services.trust.tdo import tdo
from app.services.trust.wrong_hit_detector import wrong_hit_detector
from app.services.router.model_router import model_router
from app.services.rag.knowledge_store import knowledge_store
from app.services.llm.generator import llm_generator
from app.services.llm.validator import answer_validator
from app.services.cache.admission_engine import cache_admission_engine
from app.services.security.cache_security_engine import cache_security_engine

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

    # Enforce per-workspace API Key / Widget Key access rules if enabled
    verify_workspace_access(db, tenant.id, request=request, user=user, allow_widget_key=True)

    # Load active runtime configuration dynamically from DB
    live_settings = settings_manager.get_settings(db)

    # Step 1.5: Cache Security Engine (Module 13: Prompt Injection / Poisoning Check)
    if live_settings.prompt_injection_detection_enabled:
        is_safe, threat_type, severity = cache_security_engine.inspect_query(
            db=db,
            query=query_in.query,
            tenant_id=tenant.id,
            request_id=request_id,
        )
        if not is_safe:
            duration_ms = (time.perf_counter() - start_time) * 1000
            trace = TraceMetadata(
                request_id=request_id,
                cache_hit=False,
                wrong_cache_candidate_detected=False,
                rejection_reason=f"Security Gate Intercepted: {threat_type} ({severity})",
                selected_model="security_blocked",
                latency_ms=round(duration_ms, 2),
                cache_admission_status="SECURITY_BLOCKED",
            )
            return QueryResponse(
                request_id=request_id,
                query=query_in.query,
                answer=f"[Security Alert: Request Blocked] A {threat_type} ({severity}) was intercepted by SafeCache X Security Gate.",
                source="security_blocked",
                trace=trace,
            )

    # Step 2: Query Processing (Clean, Normalize, Intent, Entity, Numerical, PII check)
    processed = query_processor.process(query_in.query, mask_pii=live_settings.pii_masking_enabled)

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
            strong_threshold=live_settings.strong_threshold,
            potential_threshold=live_settings.potential_threshold,
            weak_threshold=live_settings.weak_threshold,
        )

        if candidates:
            top_candidate = candidates[0]
            similarity_score = top_candidate.similarity_score

            # Step 5: Multi-Dimensional Similarity Analysis (Module 5)
            multi_dim_score = multi_dimensional_analyzer.analyze(
                processed,
                top_candidate,
                weights={
                    "semantic_weight": live_settings.semantic_weight,
                    "intent_weight": live_settings.intent_weight,
                    "entity_weight": live_settings.entity_weight,
                    "numerical_weight": live_settings.numerical_weight,
                    "attribute_weight": live_settings.attribute_weight,
                },
            )

            # Step 6: Trust Decision Orchestrator (Module 6)
            decision, reason, _ = tdo.evaluate(processed, top_candidate, multi_dim_score)
            tdo_decision = decision
            rejection_reason = None if decision == TrustDecision.SERVE else reason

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
            elif decision == TrustDecision.QUARANTINE:
                cache_hit = False
                wrong_candidate_detected = True
                source_label = "cache_quarantined"
                tdo.quarantine_entry(db, top_candidate.entry_id, reason)
            else:  # REVALIDATE or REJECT
                cache_hit = False
                source_label = "cache_revalidate"
        else:
            source_label = "cache_miss"
    else:
        source_label = "cache_bypassed"

    # Step 8: Phase 4 AI Pipeline Execution (if Cache Miss, Regenerate, or Bypassed)
    routing_info = None
    grounding_info = None
    admitted_status = "CACHE_HIT" if cache_hit else "SKIPPED"
    context_chunks = []
    exec_cost = 0.0001 if cache_hit else 0.0
    input_tokens = len(query_in.query.split())
    output_tokens = len(answer_text.split()) if cache_hit else 0

    if not cache_hit:
        # A. Adaptive Model Routing (Module 8)
        routing_info = model_router.route_query(
            db=db,
            query=processed,
            routing_mode=query_in.routing_mode.value,
            forced_model=query_in.forced_model,
            complexity_threshold=live_settings.complexity_threshold,
        )

        # B. RAG / Knowledge Retrieval (Module 9)
        context_chunks = knowledge_store.retrieve_context(
            query_embedding=embedding,
            tenant_id=tenant.id,
            top_k=3,
        )
        if not context_chunks and tenant.name != tenant.id:
            context_chunks = knowledge_store.retrieve_context(
                query_embedding=embedding,
                tenant_id=tenant.name,
                top_k=3,
            )

        # C. Context-Grounded Answer Generation (Module 10)
        fresh_answer, exec_metrics = llm_generator.generate(
            db=db,
            request_id=request_id,
            query=query_in.query,
            routing=routing_info,
            context_chunks=context_chunks,
            tenant_id=tenant.id,
        )
        answer_text = fresh_answer
        input_tokens = exec_metrics["input_tokens"]
        output_tokens = exec_metrics["output_tokens"]
        exec_cost = exec_metrics["cost"]

        # D. Source-Grounded Answer Validation (Module 11)
        grounding_info = answer_validator.validate(
            query=query_in.query,
            answer=fresh_answer,
            context_chunks=context_chunks,
        )

        # E. Cache Admission Engine (Module 12)
        is_admitted, admitted_entry, admission_reason = cache_admission_engine.evaluate_and_admit(
            db=db,
            query=query_in.query,
            answer=fresh_answer,
            grounding=grounding_info,
            context_chunks=context_chunks,
            routing=routing_info,
            tenant_id=tenant.id,
            cost=exec_cost,
        )
        admitted_status = "ADMITTED" if is_admitted else "ADMISSION_REJECTED"
        source_label = f"llm_regenerated ({routing_info.selected_model})" if wrong_candidate_detected else f"llm_fresh ({routing_info.selected_model})"

    else:
        # Record real counterfactual savings on cache hit
        hit_op_cost = 0.00013
        hit_cf_cost = 0.005
        hit_cost_rec = CostRecord(
            id=str(uuid.uuid4()),
            request_id=request_id,
            tenant_id=tenant.id,
            llm_cost=0.0,
            embedding_cost=0.00002,
            vector_retrieval_cost=0.00005,
            verification_cost=0.00005,
            storage_cost=0.00001,
            total_operational_cost=hit_op_cost,
            counterfactual_cost=hit_cf_cost,
            savings=round(hit_cf_cost - hit_op_cost, 6),
        )
        db.add(hit_cost_rec)

    duration_ms = (time.perf_counter() - start_time) * 1000

    # Step 9: Record Request Log in Database
    selected_model_name = "semantic_cache" if cache_hit else (routing_info.selected_model if routing_info else "model_router_fallback")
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
        cache_entry_id=top_candidate.entry_id if (top_candidate and cache_hit) else None,
        similarity_score=similarity_score,
        tdo_decision=tdo_decision.value if tdo_decision else None,
        selected_model=selected_model_name,
        final_response=answer_text,
        latency_ms=duration_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost=exec_cost,
        status_code=200,
    )
    db.add(request_log)
    db.commit()

    # Build Trace Metadata
    saved_cost = max(0.0, 0.005 - exec_cost) if cache_hit else 0.0
    matched_docs = [c.document_title for c in context_chunks] if context_chunks else (
        [top_candidate.source_document_id] if (top_candidate and top_candidate.source_document_id) else []
    )

    trace = TraceMetadata(
        request_id=request_id,
        cache_hit=cache_hit,
        similarity_score=similarity_score,
        multi_dim_analysis=multi_dim_score,
        tdo_decision=tdo_decision,
        wrong_cache_candidate_detected=wrong_candidate_detected,
        rejection_reason=rejection_reason,
        selected_model=selected_model_name,
        routing_category="cache" if cache_hit else (routing_info.category.value if routing_info else "cheap"),
        token_usage={
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        },
        latency_ms=round(duration_ms, 2),
        estimated_cost=round(exec_cost, 6),
        estimated_saved_cost=round(saved_cost, 6),
        cache_admission_status=admitted_status,
        grounding_verdict=grounding_info.verdict if grounding_info else ("GROUNDED_CACHE" if cache_hit else None),
        grounding_score=grounding_info.grounding_score if grounding_info else (1.0 if cache_hit else None),
        source_documents=matched_docs,
    )

    return QueryResponse(
        request_id=request_id,
        query=query_in.query,
        answer=answer_text,
        source=source_label,
        trace=trace,
    )
