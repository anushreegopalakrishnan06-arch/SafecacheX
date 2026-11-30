import uuid
import datetime
import logging
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.entities import CacheEntry, SourceDocument, BackgroundJob

logger = logging.getLogger("safecache.freshness_engine")


class KnowledgeFreshnessEngine:
    """
    Module 14: Knowledge Freshness Engine.
    Monitors knowledge document versions and selective cache staleness.
    Automatically identifies and marks cache entries as OUTDATED when
    underlying source documents or policies are updated.
    """

    def scan_and_reconcile(self, db: Session, tenant_id: str = "default-tenant") -> Dict[str, Any]:
        """
        Executes a comprehensive freshness reconciliation scan across all cache entries.
        """
        start_time = datetime.datetime.utcnow()
        job_id = str(uuid.uuid4())

        # Create BackgroundJob record
        job = BackgroundJob(
            id=job_id,
            job_type="FRESHNESS_SYNC",
            status="RUNNING",
            started_at=start_time,
        )
        db.add(job)
        db.commit()

        # Query all active cache entries with source document lineage
        stmt = select(CacheEntry).where(
            CacheEntry.is_active == True,
            CacheEntry.source_document_id != None,
        )
        if tenant_id and tenant_id != "all":
            stmt = stmt.where(CacheEntry.tenant_id == tenant_id)

        entries = db.execute(stmt).scalars().all()
        processed_count = len(entries)
        outdated_count = 0
        reconciled_details = []

        # Load latest source document map
        doc_stmt = select(SourceDocument)
        docs = {d.id: d for d in db.execute(doc_stmt).scalars().all()}

        for entry in entries:
            doc = docs.get(entry.source_document_id)
            if not doc:
                continue

            # Compare version and hash
            is_stale = False
            staleness_reason = []

            if doc.current_version > entry.document_version:
                is_stale = True
                staleness_reason.append(
                    f"Newer document version exists (Document v{doc.current_version} > Cached v{entry.document_version})"
                )

            if doc.content_hash != entry.document_hash:
                is_stale = True
                staleness_reason.append("Source document SHA-256 content hash mismatch")

            if is_stale:
                outdated_count += 1
                if entry.trust_status != "OUTDATED":
                    entry.trust_status = "OUTDATED"
                    entry.updated_at = datetime.datetime.utcnow()
                reconciled_details.append({
                    "entry_id": entry.id,
                    "query": entry.query[:60],
                    "document_title": doc.filename,
                    "cached_version": entry.document_version,
                    "current_version": doc.current_version,
                    "reasons": staleness_reason,
                })
                logger.info(f"FreshnessEngine: Entry {entry.id} marked OUTDATED. Reasons: {staleness_reason}")

        # Complete job
        end_time = datetime.datetime.utcnow()
        job.status = "COMPLETED"
        job.items_processed = processed_count
        job.items_updated = outdated_count
        job.completed_at = end_time
        db.commit()

        return {
            "job_id": job_id,
            "status": "COMPLETED",
            "items_processed": processed_count,
            "stale_entries_detected": outdated_count,
            "duration_ms": round((end_time - start_time).total_seconds() * 1000, 2),
            "reconciled_entries": reconciled_details,
        }

    def list_stale_entries(self, db: Session, tenant_id: str = "default-tenant") -> List[Dict[str, Any]]:
        """Returns all currently active entries flagged as OUTDATED."""
        stmt = select(CacheEntry).where(
            CacheEntry.is_active == True,
            CacheEntry.trust_status == "OUTDATED",
        )
        if tenant_id and tenant_id != "all":
            stmt = stmt.where(CacheEntry.tenant_id == tenant_id)

        items = db.execute(stmt).scalars().all()
        return [
            {
                "id": e.id,
                "query": e.query,
                "answer": e.answer,
                "source_document_id": e.source_document_id,
                "document_version": e.document_version,
                "trust_status": e.trust_status,
                "last_accessed_at": e.last_accessed_at,
            }
            for e in items
        ]


knowledge_freshness_engine = KnowledgeFreshnessEngine()
