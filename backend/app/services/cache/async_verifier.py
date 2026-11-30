import uuid
import datetime
import logging
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import select, or_

from app.models.entities import CacheEntry, BackgroundJob, VerificationLog
from app.services.trust.multi_dim_analyzer import multi_dimensional_analyzer
from app.services.trust.tdo import tdo
from app.services.query.processor import query_processor
from app.schemas.cache import CacheCandidate
from app.schemas.query import TrustDecision

logger = logging.getLogger("safecache.async_verifier")


class AsyncVerificationWorker:
    """
    Module 15: Asynchronous Verification Engine.
    Continuous background auditor that re-evaluates borderline (REVALIDATE)
    or frequently accessed cache entries to maintain fleet-wide reliability.
    """

    def run_verification_cycle(self, db: Session, tenant_id: str = "default-tenant") -> Dict[str, Any]:
        """
        Executes a re-verification cycle over borderline or unverified cache entries.
        """
        start_time = datetime.datetime.utcnow()
        job_id = str(uuid.uuid4())

        job = BackgroundJob(
            id=job_id,
            job_type="CACHE_REVALIDATION",
            status="RUNNING",
            started_at=start_time,
        )
        db.add(job)
        db.commit()

        # Find entries needing verification (trust_status == REVALIDATE or never audited)
        stmt = select(CacheEntry).where(
            CacheEntry.is_active == True,
            or_(
                CacheEntry.trust_status == "REVALIDATE",
                CacheEntry.access_count >= 5,
            )
        )
        if tenant_id and tenant_id != "all":
            stmt = stmt.where(CacheEntry.tenant_id == tenant_id)

        entries = db.execute(stmt).scalars().all()
        processed = len(entries)
        upgraded = 0
        demoted = 0

        for entry in entries:
            # Construct candidate structure for evaluation
            candidate = CacheCandidate(
                entry_id=entry.id,
                vector_id=entry.vector_id,
                query=entry.query,
                answer=entry.answer,
                similarity_score=1.0,  # Exact query matching for internal verification
                candidate_tier="STRONG",
                tenant_id=entry.tenant_id,
                source_document_id=entry.source_document_id,
                document_version=entry.document_version,
                document_hash=entry.document_hash,
                trust_status=entry.trust_status,
                trust_score=entry.trust_score,
                access_count=entry.access_count,
                created_at=entry.created_at,
            )

            proc = query_processor.process(entry.query)
            multi_dim = multi_dimensional_analyzer.analyze(proc, candidate)
            decision, reason, _ = tdo.evaluate(proc, candidate, multi_dim)

            # Record in verification_logs
            v_log = VerificationLog(
                id=str(uuid.uuid4()),
                cache_entry_id=entry.id,
                request_id=f"async_job_{job_id[:8]}",
                verification_type="ASYNC_BACKGROUND_AUDIT",
                verdict=decision.value,
                confidence_score=multi_dim.overall_weighted_score,
                discrepancies={"flags": multi_dim.mismatch_flags, "reason": reason},
                details=f"Async Verification Worker: {decision.value} ({reason})",
                verification_cost=0.00005,
                created_at=datetime.datetime.utcnow(),
            )
            db.add(v_log)

            if decision == TrustDecision.SERVE and entry.trust_status != "TRUSTED":
                entry.trust_status = "TRUSTED"
                entry.trust_score = multi_dim.overall_weighted_score
                upgraded += 1
            elif decision in [TrustDecision.REGENERATE, TrustDecision.REJECT]:
                entry.trust_status = "OUTDATED"
                demoted += 1

        end_time = datetime.datetime.utcnow()
        job.status = "COMPLETED"
        job.items_processed = processed
        job.items_updated = upgraded + demoted
        job.completed_at = end_time
        db.commit()

        logger.info(
            f"AsyncVerificationWorker: Job {job_id} finished. Processed {processed}, "
            f"Upgraded {upgraded}, Demoted {demoted}."
        )

        return {
            "job_id": job_id,
            "status": "COMPLETED",
            "items_processed": processed,
            "items_upgraded": upgraded,
            "items_demoted": demoted,
            "duration_ms": round((end_time - start_time).total_seconds() * 1000, 2),
        }

    def list_jobs(self, db: Session, limit: int = 20) -> List[BackgroundJob]:
        stmt = select(BackgroundJob).order_by(BackgroundJob.started_at.desc()).limit(limit)
        return list(db.execute(stmt).scalars().all())


async_verifier = AsyncVerificationWorker()
