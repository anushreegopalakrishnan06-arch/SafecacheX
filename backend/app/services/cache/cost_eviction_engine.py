import datetime
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.entities import CacheEntry, CostRecord, RequestLog, Tenant
from app.services.cache.vector_store import vector_store
from app.schemas.cost import CostAnalytics, EvictionResult

logger = logging.getLogger("safecache.cost_eviction")


class CostAndEvictionEngine:
    """
    Module 16: Cost & Cache Management Engine.
    - Tracks multi-dimensional operational expenses and financial savings from live DB records.
    - Computes counterfactual baseline savings (LLM cost if no cache existed).
    - Implements intelligent cache eviction (LRU, LFU, Cost-Weighted Value).
    """

    def _resolve_tenant(self, db: Session, tenant_id: Optional[str]) -> Optional[str]:
        if not tenant_id or tenant_id == "all":
            return None
        t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
        return t.id if t else tenant_id

    def compute_analytics(self, db: Session, tenant_id: Optional[str] = None) -> CostAnalytics:
        """
        Aggregates operational expenses vs counterfactual costs directly from database.
        """
        resolved_tenant = self._resolve_tenant(db, tenant_id)

        req_query = select(RequestLog)
        if resolved_tenant:
            req_query = req_query.where(RequestLog.tenant_id == resolved_tenant)
        requests = db.execute(req_query).scalars().all()

        total_queries = len(requests)
        cache_hits = sum(1 for r in requests if r.cache_hit)
        cache_misses = total_queries - cache_hits
        hit_rate = round((cache_hits / total_queries * 100.0), 2) if total_queries > 0 else 0.0

        # Query operational cost records
        cost_query = select(CostRecord)
        if resolved_tenant:
            cost_query = cost_query.where(CostRecord.tenant_id == resolved_tenant)
        cost_records = db.execute(cost_query).scalars().all()

        total_llm_cost = sum(c.llm_cost for c in cost_records)
        total_embed_cost = sum(c.embedding_cost for c in cost_records)
        total_retrieval_cost = sum(c.vector_retrieval_cost for c in cost_records)
        total_verify_cost = sum(c.verification_cost for c in cost_records)
        total_actual_cost = round(
            total_llm_cost + total_embed_cost + total_retrieval_cost + total_verify_cost,
            5
        )

        # Counterfactual baseline from real records (or $0.005/query baseline if legacy records lack counterfactual_cost)
        counterfactual_cost = round(
            sum((c.counterfactual_cost or 0.005) for c in cost_records) if cost_records else (total_queries * 0.005),
            4
        )
        net_savings = round(max(0.0, counterfactual_cost - total_actual_cost), 4)
        savings_pct = round((net_savings / counterfactual_cost * 100.0), 2) if counterfactual_cost > 0 else 0.0

        # Real token savings summed from actual cache hit RequestLogs
        tokens_saved = sum((r.input_tokens or 0) + (r.output_tokens or 0) for r in requests if r.cache_hit)

        breakdown = {
            "llm_generation_cost": round(total_llm_cost, 5),
            "vector_embedding_cost": round(total_embed_cost, 5),
            "chroma_retrieval_cost": round(total_retrieval_cost, 5),
            "trust_verification_cost": round(total_verify_cost, 5),
        }

        return CostAnalytics(
            total_queries=total_queries,
            cache_hits=cache_hits,
            cache_misses=cache_misses,
            cache_hit_rate=hit_rate,
            actual_operational_cost=total_actual_cost,
            counterfactual_cost=counterfactual_cost,
            net_savings=net_savings,
            savings_percentage=savings_pct,
            total_tokens_saved=tokens_saved,
            cost_breakdown=breakdown,
        )

    def evict_entries(
        self,
        db: Session,
        policy: str = "cost_weighted",
        target_count: int = 5,
        tenant_id: Optional[str] = None,
    ) -> EvictionResult:
        """
        Evicts entries according to the chosen policy (lru, lfu, cost_weighted).
        """
        resolved_tenant = self._resolve_tenant(db, tenant_id)
        stmt = select(CacheEntry).where(CacheEntry.is_active == True)
        if resolved_tenant:
            stmt = stmt.where(CacheEntry.tenant_id == resolved_tenant)

        entries = list(db.execute(stmt).scalars().all())
        if not entries:
            return EvictionResult(
                policy=policy,
                evicted_count=0,
                evicted_entry_ids=[],
                freed_memory_estimated_bytes=0,
            )

        now = datetime.datetime.utcnow()

        if policy == "lru":
            entries.sort(key=lambda e: e.last_accessed_at or e.created_at)
        elif policy == "lfu":
            entries.sort(key=lambda e: e.access_count)
        else:  # cost_weighted
            def score(e: CacheEntry) -> float:
                age_days = max(0.01, (now - e.created_at).total_seconds() / 86400.0)
                gen_cost = getattr(e, "generation_cost", 0.0001) or 0.0001
                value = (gen_cost * (e.access_count + 1)) / (age_days + 1.0)
                if e.trust_status in ["OUTDATED", "QUARANTINED"]:
                    return 0.0
                return value

            entries.sort(key=score)

        to_evict = entries[:target_count]
        evicted_ids = []

        for entry in to_evict:
            entry.is_active = False
            vector_store.delete(entry.vector_id)
            evicted_ids.append(entry.id)
            logger.info(f"CostEvictionEngine: Evicted cache entry {entry.id} via policy '{policy}'")

        db.commit()

        # Actual payload byte estimation from stored query + answer + 384*4 float vector
        estimated_freed = sum(
            len((e.query or "").encode("utf-8")) + len((e.answer or "").encode("utf-8")) + (384 * 4)
            for e in to_evict
        )

        return EvictionResult(
            policy=policy,
            evicted_count=len(evicted_ids),
            evicted_entry_ids=evicted_ids,
            freed_memory_estimated_bytes=estimated_freed,
        )


cost_eviction_engine = CostAndEvictionEngine()
