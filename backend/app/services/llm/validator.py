import re
import logging
from typing import List, Optional, Set
from app.schemas.rag import GroundingEvaluation, ChunkRetrievalResult

logger = logging.getLogger("safecache.answer_validator")


class AnswerValidator:
    """
    Module 11: Source-Grounded Answer Validation.
    Evaluates newly generated LLM responses against retrieved context documents:
    - Verifies numerical facts, dates, and amounts against source text.
    - Verifies named entities and specialized terms against source text.
    - Computes a deterministic grounding and faithfulness score.
    - Identifies unsupported hallucinations before admission into semantic cache.
    """

    def validate(
        self,
        query: str,
        answer: str,
        context_chunks: List[ChunkRetrievalResult],
        grounding_threshold: float = 0.70,
    ) -> GroundingEvaluation:
        """
        Evaluates answer faithfulness against retrieved source context chunks.
        """
        # Case 1: Open domain query without retrieved context
        if not context_chunks:
            ans_l = answer.lower()
            unavailable_markers = (
                "unable to generate a verified answer",
                "temporarily unavailable",
                "generated a response for",
            )
            if any(m in ans_l for m in unavailable_markers):
                return GroundingEvaluation(
                    is_grounded=False,
                    grounding_score=0.0,
                    verdict="UNVERIFIED",
                    unsupported_claims=["Live AI provider unavailable and no tenant documents matched."],
                    matched_sources=[],
                    reason="No supporting knowledge documents found for this tenant and live AI execution was unavailable.",
                )
            return GroundingEvaluation(
                is_grounded=True,
                grounding_score=0.85,
                verdict="OPEN_DOMAIN",
                unsupported_claims=[],
                matched_sources=[],
                reason="Open-domain query without specific knowledge base constraints.",
            )

        # Combine all source context text
        all_context = " ".join([c.content for c in context_chunks]).lower()
        matched_sources = list({f"{c.document_title} (v{c.document_version})" for c in context_chunks})

        answer_lower = answer.lower()
        unsupported_claims = []
        scores = []

        # 1. Numerical & Quantitative Consistency Check
        # Extract numerical expressions from answer: prices, dates, percentages, numbers
        ans_numericals = set(re.findall(r"(?:\$\d+(?:\.\d+)?|\d+(?:\.\d+)?%|\b\d{4}\b|\b\d+\b)", answer))
        # Filter out trivial 1 or 2
        sig_numericals = {n for n in ans_numericals if not (len(n) == 1 and n in "0123456789")}

        if sig_numericals:
            supported_nums = 0
            for num in sig_numericals:
                if num.lower() in all_context:
                    supported_nums += 1
                else:
                    unsupported_claims.append(f"Unverified number: '{num}'")

            num_score = supported_nums / len(sig_numericals)
            scores.append((num_score, 0.40))  # 40% weight to numerical precision
        else:
            scores.append((1.0, 0.20))

        # 2. Entity and Term Overlap Check
        words_ans = set(re.findall(r"\b[a-zA-Z]{4,}\b", answer_lower))
        stopwords = {
            "this", "that", "with", "from", "have", "were", "which", "there", "their",
            "about", "would", "these", "other", "could", "after", "first", "shall",
            "based", "verified", "source", "documentation", "using", "engine", "response"
        }
        content_words = words_ans - stopwords

        if content_words:
            matched_words = {w for w in content_words if w in all_context}
            term_score = len(matched_words) / len(content_words)
            scores.append((min(1.0, term_score * 1.3), 0.40))  # 40% weight
        else:
            scores.append((0.9, 0.40))

        # 3. Context Length and Grounding Ratio
        total_weight = sum(w for _, w in scores)
        overall_score = sum(s * w for s, w in scores) / total_weight if total_weight > 0 else 0.5

        # Penalize if critical numbers were hallucinated
        if any("Unverified number" in c for c in unsupported_claims):
            overall_score = min(0.45, overall_score * 0.6)

        overall_score = round(max(0.05, min(1.0, overall_score)), 3)

        if overall_score >= grounding_threshold:
            verdict = "FAITHFUL"
            reason = f"Answer strongly grounded in source documents ({len(matched_sources)} sources matched)."
            is_grounded = True
        elif overall_score >= 0.50:
            verdict = "PARTIAL"
            reason = f"Answer partially grounded ({overall_score:.2f}); some claims lack direct documentation support."
            is_grounded = False
        else:
            verdict = "HALLUCINATED"
            reason = f"Answer contains unsupported figures or factual discrepancies: {unsupported_claims[:2]}."
            is_grounded = False

        logger.info(f"AnswerValidator: Verdict={verdict}, Score={overall_score:.3f}. Unsupported: {unsupported_claims}")

        return GroundingEvaluation(
            is_grounded=is_grounded,
            grounding_score=overall_score,
            verdict=verdict,
            unsupported_claims=unsupported_claims,
            matched_sources=matched_sources,
            reason=reason,
        )


answer_validator = AnswerValidator()
