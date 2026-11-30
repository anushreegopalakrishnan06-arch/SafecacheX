import datetime
import logging
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from app.models.entities import CacheEntry, CostRecord, RequestLog
from app.services.cache.vector_store import vector_store
from app.schemas.cost import CostAnalytics, EvictionResult

logger = logging.getLogger("safecache.cost_eviction")


class CostAndEvictionEngine:
    """
    Module 16: Cost & Cache Management Engine.
    - Tracks multi-dimensional operational expenses and financial savings.
    - Computes counterfactual baseline savings (LLM cost if no cache existed).
    - Implements intelligent cache eviction (LRU, LFU, Cost-Weighted Value).
    """

    def compute_analytics(self, db: Session, tenant_id: Optional[str] = None) -> CostAnalytics:
        """
        Aggregates operational expenses vs counterfactual costs directly from database.
        """
        req_query = select(RequestLog)
        if tenant_id and tenant_id != "all":
            req_query = req_query.where(RequestLog.tenant_id == tenant_id)
        requests = db.execute(req_query).scalars().all()

        total_queries = len(requests)
        cache_hits = sum(1 for r in requests if r.cache_hit)
        cache_misses = total_queries - cache_hits
        hit_rate = round((cache_hits / total_queries * 100.0), 2) if total_queries > 0 else 0.0

        # Query operational cost records
        cost_query = select(CostRecord)
        if tenant_id and tenant_id != "all":
            cost_query = cost_query.where(CostRecord.tenant_id == tenant_id)
        cost_records = db.execute(cost_query).scalars().all()

        total_llm_cost = sum(c.llm_cost for c in cost_records)
        total_embed_cost = sum(c.embedding_cost for c in cost_records)
        total_retrieval_cost = sum(c.vector_retrieval_cost for c in cost_records)
        total_verify_cost = sum(c.verification_cost for c in cost_records)
        total_actual_cost = round(
            total_llm_cost + total_embed_cost + total_retrieval_cost + total_verify_cost,
            5
        )

        # Baseline counterfactual: Powerful LLM ($0.005 / request) called every time
        counterfactual_cost = round(total_queries * 0.005, 4)
        net_savings = round(max(0.0, counterfactual_cost - total_actual_cost), 4)
        savings_pct = round((net_savings / counterfactual_cost * 100.0), 2) if counterfactual_cost > 0 else 0.0

        # Tokens saved: approximate ~350 tokens saved per cache hit
        tokens_saved = cache_hits * 350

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
        tenant_id: Optional[str] = "default-tenant",
    ) -> EvictionResult:
        """
        Evicts entries according to the chosen policy (lru, lfu, cost_weighted).
        """
        stmt = select(CacheEntry).where(CacheEntry.is_active == True)
        if tenant_id and tenant_id != "all":
            stmt = stmt.where(CacheEntry.tenant_id == tenant_id)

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
            # Oldest last_accessed_at first
            entries.sort(key=lambda e: e.last_accessed_at or e.created_at)
        elif policy == "lfu":
            # Lowest access_count first
            entries.sort(key=lambda e: e.access_count)
        else:  # cost_weighted
            # Lower score = lower economic retention value = evicted first
            def score(e: CacheEntry) -> float:
                age_days = max(0.01, (now - e.created_at).total_seconds() / 86400.0)
                gen_cost = getattr(e, "generation_cost", 0.0001) or 0.0001
                value = (gen_cost * (e.access_count + 1)) / (age_days + 1.0)
                # Outdated or quarantined entries have value 0
                if e.trust_status in ["OUTDATED", "QUARANTINED"]:
                    return 0.0
                return value

            entries.sort(key=score)

        to_evict = entries[:target_count]
        evicted_ids = []

        for entry in to_evict:
            entry.is_active = False
            # Remove vector from vector database
            vector_store.delete(entry.vector_id)
            evicted_ids.append(entry.id)
            logger.info(f"CostEvictionEngine: Evicted cache entry {entry.id} via policy '{policy}'")

        db.commit()

        # Approximate 1.5 KB per cache entry (text + vector embedding)
        estimated_freed = len(evicted_ids) * 1536

        return EvictionResult(
            policy=policy,
            evicted_count=len(evicted_ids),
            evicted_entry_ids=evicted_ids,
            freed_memory_estimated_bytes=estimated_freed,
        )


cost_eviction_engine = CostAndEvictionEngine()
