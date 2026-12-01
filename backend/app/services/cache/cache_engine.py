import uuid
import datetime
import logging
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select, update

from app.core.config import settings
from app.models.entities import CacheEntry, CacheAccessLog
from app.schemas.cache import CacheCandidate, CandidateTier
from app.services.cache.vector_store import vector_store

logger = logging.getLogger("safecache.cache_engine")


class SemanticCacheEngine:
    """
    Module 4: Semantic Cache Engine.
    - Searches vector database for candidate matches.
    - Applies configurable similarity thresholds.
    - Synchronizes vector storage with SQL cache metadata.
    - Tracks cache access and frequency.
    - Implements duplicate detection and in-place cache admission updates.
    """

    def __init__(
        self,
        strong_threshold: float = settings.SIMILARITY_STRONG_THRESHOLD,
        potential_threshold: float = settings.SIMILARITY_POTENTIAL_THRESHOLD,
        weak_threshold: float = settings.SIMILARITY_WEAK_THRESHOLD,
    ):
        self.strong_threshold = strong_threshold
        self.potential_threshold = potential_threshold
        self.weak_threshold = weak_threshold

    def classify_similarity(
        self,
        score: float,
        strong_threshold: Optional[float] = None,
        potential_threshold: Optional[float] = None,
        weak_threshold: Optional[float] = None,
    ) -> str:
        """Categorizes raw cosine similarity score against live configurable thresholds."""
        s_th = strong_threshold if strong_threshold is not None else self.strong_threshold
        p_th = potential_threshold if potential_threshold is not None else self.potential_threshold
        w_th = weak_threshold if weak_threshold is not None else self.weak_threshold

        if score >= s_th:
            return CandidateTier.STRONG
        elif score >= p_th:
            return CandidateTier.POTENTIAL
        elif score >= w_th:
            return CandidateTier.WEAK
        return CandidateTier.MISS

    def search_candidates(
        self,
        db: Session,
        query_embedding: List[float],
        tenant_id: str,
        top_k: int = 5,
        strong_threshold: Optional[float] = None,
        potential_threshold: Optional[float] = None,
        weak_threshold: Optional[float] = None,
    ) -> List[CacheCandidate]:
        """
        Executes vector search and retrieves rich CacheCandidate entries from database.
        """
        # Step 1: Search vector store
        vector_results = vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            tenant_id=tenant_id,
        )

        if not vector_results:
            return []

        candidates: List[CacheCandidate] = []

        # Step 2: Fetch SQL records for matched vector IDs
        for res in vector_results:
            vector_id = res["vector_id"]
            sim_score = res["similarity"]
            tier = self.classify_similarity(
                sim_score,
                strong_threshold=strong_threshold,
                potential_threshold=potential_threshold,
                weak_threshold=weak_threshold,
            )

            stmt = select(CacheEntry).where(
                CacheEntry.vector_id == vector_id,
                CacheEntry.tenant_id == tenant_id,
                CacheEntry.is_active == True,
            )
            entry = db.execute(stmt).scalar_one_or_none()

            if entry:
                candidates.append(
                    CacheCandidate(
                        entry_id=entry.id,
                        vector_id=entry.vector_id,
                        query=entry.query,
                        answer=entry.answer,
                        similarity_score=sim_score,
                        candidate_tier=tier,
                        tenant_id=entry.tenant_id,
                        source_document_id=entry.source_document_id,
                        document_version=entry.document_version,
                        document_hash=entry.document_hash,
                        trust_status=entry.trust_status,
                        trust_score=entry.trust_score,
                        access_count=entry.access_count,
                        created_at=entry.created_at,
                    )
                )

        return candidates

    def admit_entry(
        self,
        db: Session,
        query: str,
        normalized_query: str,
        answer: str,
        embedding: List[float],
        tenant_id: str = "default-tenant",
        source_document_id: Optional[str] = None,
        document_version: int = 1,
        document_hash: Optional[str] = None,
        trust_status: str = "TRUSTED",
        trust_score: float = 1.0,
        model_used: Optional[str] = None,
        generation_cost: float = 0.0,
    ) -> CacheEntry:
        """
        Stores a verified response into both Vector Store and Database.
        Implements duplicate detection: updates existing record if query already exists.
        """
        # Duplicate detection: check if exact normalized query already exists for this tenant
        existing_stmt = select(CacheEntry).where(
            CacheEntry.normalized_query == normalized_query,
            CacheEntry.tenant_id == tenant_id,
            CacheEntry.is_active == True,
        )
        existing = db.execute(existing_stmt).scalars().first()

        if existing:
            # Update existing entry
            existing.answer = answer
            existing.source_document_id = source_document_id
            existing.document_version = document_version
            existing.document_hash = document_hash
            existing.trust_status = trust_status
            existing.trust_score = trust_score
            existing.model_used = model_used
            existing.last_accessed_at = datetime.datetime.utcnow()

            # Update vector store
            metadata = {
                "entry_id": existing.id,
                "tenant_id": tenant_id,
                "source_document_id": source_document_id or "",
                "document_version": document_version,
                "trust_status": trust_status,
            }
            vector_store.add(
                vector_id=existing.vector_id,
                embedding=embedding,
                document=normalized_query,
                metadata=metadata,
            )

            db.commit()
            db.refresh(existing)
            logger.info(f"Updated existing cache entry {existing.id} for tenant '{tenant_id}'")
            return existing

        # New cache admission
        vector_id = f"vec_{uuid.uuid4().hex[:12]}"
        entry_id = str(uuid.uuid4())

        # 1. Add to Vector DB
        metadata = {
            "entry_id": entry_id,
            "tenant_id": tenant_id,
            "source_document_id": source_document_id or "",
            "document_version": document_version,
            "trust_status": trust_status,
        }
        vector_store.add(
            vector_id=vector_id,
            embedding=embedding,
            document=normalized_query,
            metadata=metadata,
        )

        # 2. Add to SQL Database
        entry = CacheEntry(
            id=entry_id,
            tenant_id=tenant_id,
            source_document_id=source_document_id,
            query=query,
            normalized_query=normalized_query,
            answer=answer,
            vector_id=vector_id,
            document_version=document_version,
            document_hash=document_hash,
            trust_status=trust_status,
            trust_score=trust_score,
            model_used=model_used,
            generation_cost=generation_cost,
            access_count=0,
            is_active=True,
            created_at=datetime.datetime.utcnow(),
            last_accessed_at=datetime.datetime.utcnow(),
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)

        logger.info(f"Admitted new cache entry {entry_id} for tenant '{tenant_id}' (vector={vector_id})")
        return entry

    def record_access(
        self,
        db: Session,
        entry_id: str,
        request_id: str,
        similarity_score: float,
        decision: str,
    ):
        """Records cache access log and increments access frequency count."""
        access_log = CacheAccessLog(
            cache_entry_id=entry_id,
            request_id=request_id,
            similarity_score=similarity_score,
            decision=decision,
            accessed_at=datetime.datetime.utcnow(),
        )
        db.add(access_log)

        # Increment access count
        stmt = (
            update(CacheEntry)
            .where(CacheEntry.id == entry_id)
            .values(
                access_count=CacheEntry.access_count + 1,
                last_accessed_at=datetime.datetime.utcnow(),
            )
        )
        db.execute(stmt)
        db.commit()

    def invalidate_entry(self, db: Session, entry_id: str) -> bool:
        """Deactivates a cache entry and removes it from vector indexing."""
        stmt = select(CacheEntry).where(CacheEntry.id == entry_id)
        entry = db.execute(stmt).scalar_one_or_none()
        if not entry:
            return False

        entry.is_active = False
        db.commit()

        # Remove from vector index
        vector_store.delete(entry.vector_id)
        logger.info(f"Invalidated cache entry {entry_id}")
        return True


cache_engine = SemanticCacheEngine()
