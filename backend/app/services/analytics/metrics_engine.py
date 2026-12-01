import datetime
import logging
from typing import Dict, List, Any, Optional
import numpy as np
from sqlalchemy.orm import Session

from app.models.entities import (
    RequestLog,
    CacheEntry,
    CostRecord,
    SecurityEvent,
    SourceDocument,
    Tenant,
)
from app.schemas.analytics import SystemMetricsResponse

logger = logging.getLogger("safecache.metrics")


def _resolve_tenant_id(db: Session, tenant_id: Optional[str]) -> Optional[str]:
    if not tenant_id or tenant_id == "all":
        return None
    t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
    return t.id if t else tenant_id


class MetricsEngine:
    """
    Module 17: Monitoring & Real-Time Analytics Engine
    Computes live operational, economic, and security telemetry directly from DB records:
    - Real-time cache hit / miss ratio and throughput
    - P50, P95, and average latency profile
    - Counterfactual LLM token & dollar financial ROI
    - Wrong cache hit detection rate & TDO decision breakdown
    - Real 4-hour bucket traffic distribution from actual RequestLog timestamps
    """

    def get_system_metrics(self, db: Session, tenant_id: Optional[str] = None) -> SystemMetricsResponse:
        resolved_tenant = _resolve_tenant_id(db, tenant_id)

        req_query = db.query(RequestLog)
        cost_query = db.query(CostRecord)
        sec_query = db.query(SecurityEvent)
        cache_query = db.query(CacheEntry).filter(CacheEntry.is_active == True)
        doc_query = db.query(SourceDocument)

        if resolved_tenant:
            req_query = req_query.filter(RequestLog.tenant_id == resolved_tenant)
            cost_query = cost_query.filter(CostRecord.tenant_id == resolved_tenant)
            sec_query = sec_query.filter(SecurityEvent.tenant_id == resolved_tenant)
            cache_query = cache_query.filter(CacheEntry.tenant_id == resolved_tenant)
            doc_query = doc_query.filter(SourceDocument.tenant_id == resolved_tenant)

        requests = req_query.order_by(RequestLog.created_at.desc()).all()
        total_requests = len(requests)

        cache_hits = sum(1 for r in requests if r.cache_hit)
        cache_misses = total_requests - cache_hits
        hit_rate_pct = round((cache_hits / total_requests * 100), 2) if total_requests > 0 else 0.0

        # Real latency statistics
        latencies = [r.latency_ms for r in requests if r.latency_ms is not None and r.latency_ms > 0]
        if latencies:
            avg_latency = float(np.mean(latencies))
            p50_latency = float(np.percentile(latencies, 50))
            p95_latency = float(np.percentile(latencies, 95))
        else:
            avg_latency = 0.0
            p50_latency = 0.0
            p95_latency = 0.0

        # Wrong cache hit detections & TDO decisions
        decision_counts: Dict[str, int] = {
            "SERVE": 0,
            "REVALIDATE": 0,
            "REGENERATE": 0,
            "QUARANTINE": 0,
            "REJECT": 0,
        }
        model_distribution: Dict[str, int] = {}

        wrong_hits_detected = 0
        for r in requests:
            decision = r.tdo_decision or "NONE"
            decision_counts[decision] = decision_counts.get(decision, 0) + 1

            if decision in ["REGENERATE", "REJECT", "QUARANTINE"] and r.similarity_score and r.similarity_score >= 0.70:
                wrong_hits_detected += 1

            if r.selected_model:
                model_distribution[r.selected_model] = model_distribution.get(r.selected_model, 0) + 1

        total_lookups_with_similarity = sum(1 for r in requests if r.similarity_score and r.similarity_score >= 0.70)
        wrong_hit_rate_pct = round((wrong_hits_detected / total_lookups_with_similarity * 100), 2) if total_lookups_with_similarity > 0 else 0.0

        # Outdated & active cache entries / documents
        total_cache_entries = cache_query.count()
        outdated_count = cache_query.filter(CacheEntry.trust_status == "OUTDATED").count()
        total_documents = doc_query.count()

        # Security threats blocked
        security_threats = sec_query.filter(SecurityEvent.action_taken.in_(["BLOCKED", "QUARANTINED"])).count()

        # Real Financial & Token savings from DB records
        cost_records = cost_query.all()
        total_tokens_saved = sum((r.input_tokens or 0) + (r.output_tokens or 0) for r in requests if r.cache_hit)
        total_cost_saved_usd = sum(
            c.savings if c.savings and c.savings > 0 else max(0.0, (c.counterfactual_cost or 0.0) - (c.total_operational_cost or 0.0))
            for c in cost_records
        )

        # Real 4-hour time buckets aggregated directly from RequestLog.created_at
        bucket_defs = [
            ("00:00 - 04:00", 0, 4),
            ("04:00 - 08:00", 4, 8),
            ("08:00 - 12:00", 8, 12),
            ("12:00 - 16:00", 12, 16),
            ("16:00 - 20:00", 16, 20),
            ("20:00 - 24:00", 20, 24),
        ]
        bucket_counts = {label: {"requests": 0, "cache_hits": 0} for label, _, _ in bucket_defs}

        for r in requests:
            if r.created_at:
                hr = r.created_at.hour
                for label, start_h, end_h in bucket_defs:
                    if start_h <= hr < end_h:
                        bucket_counts[label]["requests"] += 1
                        if r.cache_hit:
                            bucket_counts[label]["cache_hits"] += 1
                        break

        hourly_traffic = [
            {"hour": label, "requests": bucket_counts[label]["requests"], "cache_hits": bucket_counts[label]["cache_hits"]}
            for label, _, _ in bucket_defs
        ]

        recent_requests = [
            {
                "id": r.id,
                "tenant_id": r.tenant_id,
                "query": r.raw_query,
                "cache_hit": bool(r.cache_hit),
                "similarity_score": round(r.similarity_score, 3) if r.similarity_score is not None else None,
                "tdo_decision": r.tdo_decision,
                "selected_model": r.selected_model,
                "latency_ms": round(r.latency_ms, 2) if r.latency_ms is not None else 0.0,
                "estimated_cost": round(r.estimated_cost, 6) if r.estimated_cost is not None else 0.0,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in requests[:10]
        ]

        return SystemMetricsResponse(
            total_requests=total_requests,
            cache_hits=cache_hits,
            cache_misses=cache_misses,
            hit_rate_pct=hit_rate_pct,
            avg_latency_ms=round(avg_latency, 2),
            p50_latency_ms=round(p50_latency, 2),
            p95_latency_ms=round(p95_latency, 2),
            wrong_hits_detected=wrong_hits_detected,
            wrong_hit_rate_pct=wrong_hit_rate_pct,
            outdated_entries_detected=outdated_count,
            security_threats_blocked=security_threats,
            total_tokens_saved=total_tokens_saved,
            total_cost_saved_usd=round(total_cost_saved_usd, 4),
            total_cache_entries=total_cache_entries,
            total_documents=total_documents,
            model_routing_distribution=model_distribution,
            decision_distribution=decision_counts,
            hourly_traffic=hourly_traffic,
            recent_requests=recent_requests,
        )


metrics_engine = MetricsEngine()
