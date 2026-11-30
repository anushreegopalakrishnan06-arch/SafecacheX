import logging
from typing import Tuple, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import CacheEntry
from app.schemas.query import NormalizedQuery, MultiDimScore, TrustDecision
from app.schemas.cache import CacheCandidate

logger = logging.getLogger("safecache.tdo")


class TrustDecisionOrchestrator:
    """
    Module 6: Trust Decision Orchestrator (TDO).
    Central decision-making engine of SafeCache X.
    Receives candidate cache entries and evaluates whether they can be safely served.

    Possible decisions:
    - SERVE: High trust score and clean multi-dimensional consistency.
    - REVALIDATE: Borderline confidence; requires additional verification.
    - REGENERATE: Rejected due to critical constraint/numerical/entity mismatch.
    - REJECT: Block unauthorized or severely corrupted entry.
    - QUARANTINE: Isolate a suspicious or potentially poisoned cache entry.
    """

    def __init__(
        self,
        serve_threshold: float = settings.TRUST_SERVE_THRESHOLD,
        revalidate_threshold: float = settings.TRUST_REVALIDATE_THRESHOLD,
    ):
        self.serve_threshold = serve_threshold
        self.revalidate_threshold = revalidate_threshold

    def evaluate(
        self,
        query: NormalizedQuery,
        candidate: CacheCandidate,
        multi_dim: MultiDimScore,
    ) -> Tuple[TrustDecision, str, Dict[str, Any]]:
        """
        Evaluates candidate relevance, trust status, and mismatch flags to determine
        the lifecycle decision.
        """
        score = multi_dim.overall_weighted_score
        flags = multi_dim.mismatch_flags

        # Rule 1: Check security and quarantine status
        if candidate.trust_status == "QUARANTINED" or "FLAG_QUARANTINED_ENTRY" in flags:
            reason = f"Candidate entry {candidate.entry_id} is quarantined due to security flag."
            logger.warning(f"TDO: QUARANTINE verdict -> {reason}")
            return TrustDecision.QUARANTINE, reason, {"score": score, "flags": flags}

        # Rule 2: Check for critical mismatches (Overrides high semantic similarity!)
        critical_flags = [f for f in flags if f.startswith("CRITICAL_")]
        if critical_flags:
            reason = (
                f"Candidate rejected due to critical mismatch: {'; '.join(critical_flags)}. "
                f"Semantic similarity of {multi_dim.semantic_similarity:.4f} was overridden."
            )
            logger.info(f"TDO: REGENERATE verdict (Critical mismatch) -> {reason}")
            return TrustDecision.REGENERATE, reason, {"score": score, "flags": flags, "critical_flags": critical_flags}

        # Rule 3: Check for stale / outdated document version
        if candidate.trust_status == "OUTDATED" or "FLAG_STALE_DOCUMENT" in flags:
            reason = f"Cached entry is grounded on an outdated document version (v{candidate.document_version})."
            logger.info(f"TDO: REGENERATE verdict (Outdated document) -> {reason}")
            return TrustDecision.REGENERATE, reason, {"score": score, "flags": flags}

        # Rule 4: High confidence -> SERVE
        if score >= self.serve_threshold and candidate.trust_status == "TRUSTED":
            reason = f"Candidate verified with high multi-dimensional confidence score ({score:.4f})."
            logger.info(f"TDO: SERVE verdict -> {reason}")
            return TrustDecision.SERVE, reason, {"score": score, "flags": flags}

        # Rule 5: Moderate confidence -> REVALIDATE
        if score >= self.revalidate_threshold:
            reason = f"Candidate requires revalidation before serving (Confidence: {score:.4f}, Threshold: {self.serve_threshold})."
            logger.info(f"TDO: REVALIDATE verdict -> {reason}")
            return TrustDecision.REVALIDATE, reason, {"score": score, "flags": flags}

        # Rule 6: Low confidence -> REGENERATE
        reason = f"Candidate score {score:.4f} fell below minimum acceptable threshold {self.revalidate_threshold}."
        logger.info(f"TDO: REGENERATE verdict -> {reason}")
        return TrustDecision.REGENERATE, reason, {"score": score, "flags": flags}

    def quarantine_entry(self, db: Session, entry_id: str, reason: str):
        """Quarantines a suspicious cache entry in the database."""
        entry = db.query(CacheEntry).filter(CacheEntry.id == entry_id).first()
        if entry:
            entry.trust_status = "QUARANTINED"
            db.commit()
            logger.warning(f"Cache entry {entry_id} has been moved to QUARANTINE: {reason}")


tdo = TrustDecisionOrchestrator()
