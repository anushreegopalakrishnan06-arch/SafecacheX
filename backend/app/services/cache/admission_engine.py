import datetime
import logging
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session

from app.models.entities import CacheEntry
from app.schemas.rag import GroundingEvaluation, ChunkRetrievalResult
from app.schemas.router import RoutingDecision
from app.services.cache.cache_engine import cache_engine
from app.services.query.processor import query_processor
from app.services.query.embedding import embedding_service

logger = logging.getLogger("safecache.admission_engine")


class CacheAdmissionEngine:
    """
    Module 12: Cache Admission Engine.
    Intelligently determines whether a newly generated and validated LLM answer
    qualifies for admission into the semantic cache.
    - Enforces grounding criteria (faithfulness score >= threshold).
    - Prevents caching of hallucinated or incomplete answers.
    - Attaches source document lineage (doc_id, version, hash).
    - Calculates dynamic TTL based on domain volatility and document stability.
    """

    def __init__(self, min_grounding_score: float = 0.70):
        self.min_grounding_score = min_grounding_score

    def evaluate_and_admit(
        self,
        db: Session,
        query: str,
        answer: str,
        grounding: GroundingEvaluation,
        context_chunks: List[ChunkRetrievalResult],
        routing: RoutingDecision,
        tenant_id: str = "default-tenant",
        cost: float = 0.0,
    ) -> Tuple[bool, Optional[CacheEntry], str]:
        """
        Evaluates admission policy and admits into semantic cache if qualified.
        Returns: (is_admitted, cache_entry_or_none, reason)
        """
        # Rule 1: Reject ungrounded or hallucinated answers
        if not grounding.is_grounded or grounding.grounding_score < self.min_grounding_score:
            reason = (
                f"Admission REJECTED: Low grounding score ({grounding.grounding_score:.2f} < {self.min_grounding_score}). "
                f"Reason: {grounding.reason}"
            )
            logger.info(reason)
            return False, None, reason

        # Rule 2: Minimum length & quality filter
        words = answer.strip().split()
        if len(words) < 4:
            reason = "Admission REJECTED: Response too short or trivial to cache."
            logger.info(reason)
            return False, None, reason

        if "error" in answer.lower() and len(words) < 10:
            reason = "Admission REJECTED: Transient error message detected."
            logger.info(reason)
            return False, None, reason

        # Rule 3: Do not admit out-of-scope / missing-record / unavailable fallback disclaimers into cache
        disclaimer_phrases = (
            "does not specify",
            "do not specify",
            "does not contain records",
            "no records for",
            "no records or policy details",
            "unable to generate a verified answer",
            "temporarily unavailable",
        )
        if any(phrase in answer.lower() for phrase in disclaimer_phrases):
            reason = "Admission REJECTED: Out-of-scope or missing-record disclaimer is not cacheable."
            logger.info(reason)
            return False, None, reason

        # Determine source document attribution
        source_doc_id = None
        doc_version = 1
        doc_hash = None
        if context_chunks:
            top_chunk = context_chunks[0]
            source_doc_id = top_chunk.document_id
            doc_version = top_chunk.document_version
            doc_hash = top_chunk.document_hash

        # Process and embed query for vector admission
        proc = query_processor.process(query)
        embedding = embedding_service.get_embedding(proc.normalized_query)

        # Dynamic TTL: documentation-grounded answers live 7 days; open-domain lives 24 hours
        ttl_seconds = 604800 if source_doc_id else 86400

        entry = cache_engine.admit_entry(
            db=db,
            query=query,
            normalized_query=proc.normalized_query,
            answer=answer,
            embedding=embedding,
            tenant_id=tenant_id,
            source_document_id=source_doc_id,
            document_version=doc_version,
            document_hash=doc_hash,
            trust_status="TRUSTED",
            trust_score=grounding.grounding_score,
            model_used=routing.selected_model,
            generation_cost=cost,
        )

        reason = (
            f"Admitted to Semantic Cache (ID: {entry.id}). "
            f"Grounded={grounding.verdict} ({grounding.grounding_score:.2f}), "
            f"Model={routing.selected_model}, Version=v{doc_version}."
        )
        logger.info(reason)
        return True, entry, reason


cache_admission_engine = CacheAdmissionEngine()
