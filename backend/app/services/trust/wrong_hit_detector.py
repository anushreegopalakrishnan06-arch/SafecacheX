import datetime
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.models.entities import VerificationLog, CacheEntry, RequestLog, Tenant
from app.schemas.query import TrustDecision, MultiDimScore
from app.schemas.cache import CacheCandidate

logger = logging.getLogger("safecache.wrong_hit_detector")


class WrongCacheHitDetector:
    """
    Module 7: Wrong Cache Hit Detection.
    - Prevents incorrect or stale cached answers from reaching the end user.
    - Records comprehensive rejection logs in the verification_logs audit table.
    - Computes real-time accuracy and wrong cache rejection metrics.
    """

    @classmethod
    def record_decision(
        cls,
        db: Session,
        request_id: str,
        candidate: Optional[CacheCandidate],
        decision: TrustDecision,
        reason: str,
        multi_dim: Optional[MultiDimScore] = None,
        verification_type: str = "MULTI_DIMENSIONAL_TRUST",
    ) -> VerificationLog:
        """
        Creates an immutable audit record in verification_logs.
        """
        discrepancies = multi_dim.mismatch_flags if multi_dim else []
        confidence = multi_dim.overall_weighted_score if multi_dim else 1.0

        v_log = VerificationLog(
            cache_entry_id=candidate.entry_id if candidate else None,
            request_id=request_id,
            verification_type=verification_type,
            verdict=decision.value,
            confidence_score=confidence,
            discrepancies={"flags": discrepancies, "reason": reason},
            details=(
                f"TDO Decision: {decision.value} | Reason: {reason} | "
                f"Multi-dim Score: {confidence:.4f}"
            ),
            verification_cost=0.0001,  # Lightweight local multi-dim computation expense
            created_at=datetime.datetime.utcnow(),
        )
        db.add(v_log)
        db.commit()

        if decision in [TrustDecision.REGENERATE, TrustDecision.REJECT, TrustDecision.QUARANTINE]:
            logger.warning(
                f"Wrong Cache Candidate Intercepted for Request {request_id}! "
                f"Candidate: {candidate.entry_id if candidate else 'None'} | Verdict: {decision.value} | "
                f"Reason: {reason}"
            )

        return v_log

    @classmethod
    def get_metrics(cls, db: Session, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Calculates live trust and wrong cache detection statistics directly from DB.
        """
        resolved_tenant = None
        if tenant_id and tenant_id != "all":
            t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
            resolved_tenant = t.id if t else tenant_id

        query = select(VerificationLog)
        if resolved_tenant:
            query = query.join(
                RequestLog, VerificationLog.request_id == RequestLog.id, isouter=True
            ).where(RequestLog.tenant_id == resolved_tenant)
        logs = db.execute(query).scalars().all()

        total_evaluated = len(logs)
        valid_hits = sum(1 for log in logs if log.verdict == TrustDecision.SERVE.value)
        wrong_candidates = sum(1 for log in logs if log.verdict in [
            TrustDecision.REGENERATE.value,
            TrustDecision.REJECT.value,
            TrustDecision.QUARANTINE.value
        ])
        quarantined = sum(1 for log in logs if log.verdict == TrustDecision.QUARANTINE.value)
        revalidated = sum(1 for log in logs if log.verdict == TrustDecision.REVALIDATE.value)

        wrong_hit_rate = (wrong_candidates / total_evaluated * 100) if total_evaluated > 0 else 0.0

        # Total cache entries
        c_query = select(func.count(CacheEntry.id)).where(CacheEntry.is_active == True)
        if resolved_tenant:
            c_query = c_query.where(CacheEntry.tenant_id == resolved_tenant)
        total_cache_entries = db.execute(c_query).scalar() or 0

        return {
            "total_candidates_evaluated": total_evaluated,
            "valid_cache_hits": valid_hits,
            "wrong_cache_candidates_detected": wrong_candidates,
            "quarantined_entries": quarantined,
            "revalidated_candidates": revalidated,
            "wrong_cache_detection_rate": round(wrong_hit_rate, 2),
            "total_cache_entries": total_cache_entries,
        }


wrong_hit_detector = WrongCacheHitDetector()
