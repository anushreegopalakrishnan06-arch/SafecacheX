import re
import logging
from typing import List, Tuple, Dict, Any, Set, Optional
from app.schemas.query import NormalizedQuery, MultiDimScore
from app.schemas.cache import CacheCandidate
from app.services.query.processor import query_processor

logger = logging.getLogger("safecache.multi_dim_analyzer")


class MultiDimensionalAnalyzer:
    """
    Module 5: Multi-Dimensional Similarity Analysis.
    Evaluates candidate relevance across 8 distinct semantic and contextual dimensions:
    1. Semantic similarity (from embedding)
    2. Intent similarity
    3. Entity matching
    4. Attribute / concept matching
    5. Context & constraint compatibility
    6. Numerical consistency (dates, prices, percentages, quantities)
    7. Knowledge freshness
    8. Tenant authorization compatibility

    CRITICAL RULE:
    Critical mismatches (e.g. date conflict 2024 vs 2020, conflicting entities)
    must override high semantic similarity and downgrade the candidate score!
    """

    # Weights for overall score computation (sum to 1.0)
    WEIGHT_SEMANTIC = 0.30
    WEIGHT_INTENT = 0.20
    WEIGHT_ENTITY = 0.20
    WEIGHT_NUMERICAL = 0.15
    WEIGHT_CONTEXT = 0.15

    def analyze(
        self,
        query: NormalizedQuery,
        candidate: CacheCandidate,
        weights: Optional[Dict[str, float]] = None,
    ) -> MultiDimScore:
        """
        Executes full multi-dimensional evaluation of a retrieved candidate against incoming query.
        Supports dynamic runtime weights from SystemSettings.
        """
        mismatch_flags: List[str] = []

        # 1. Semantic Similarity
        semantic_sim = max(0.0, min(1.0, candidate.similarity_score))

        # Process candidate query text for structured comparison
        candidate_proc = query_processor.process(candidate.query)

        # 2. Intent Similarity
        intent_sim, intent_flag = self._compare_intent(query.intent, candidate_proc.intent)
        if intent_flag:
            mismatch_flags.append(intent_flag)

        # 3. Entity Matching
        entity_sim, entity_flag = self._compare_entities(query.entities, candidate_proc.entities)
        if entity_flag:
            mismatch_flags.append(entity_flag)

        # 4. Attribute / Term Matching
        attribute_sim = self._compare_attributes(query.normalized_query, candidate_proc.normalized_query)

        # 5. Numerical Consistency
        numerical_sim, num_flag = self._compare_numericals(query.numerical_values, candidate_proc.numerical_values)
        if num_flag:
            mismatch_flags.append(num_flag)

        # 6. Context Compatibility & Constraints
        context_sim, ctx_flag = self._compare_context_constraints(query.cleaned_query, candidate.answer)
        if ctx_flag:
            mismatch_flags.append(ctx_flag)

        # 7. Knowledge Freshness (staleness decay)
        freshness_score = 1.0
        if candidate.trust_status == "OUTDATED":
            freshness_score = 0.3
            mismatch_flags.append("FLAG_STALE_DOCUMENT")
        elif candidate.trust_status == "QUARANTINED":
            freshness_score = 0.0
            mismatch_flags.append("FLAG_QUARANTINED_ENTRY")

        # 8. Tenant Compatibility
        tenant_compat = 1.0 if query.raw_query else 1.0
        if candidate.tenant_id != "default-tenant" and candidate.tenant_id:
            tenant_compat = 1.0  # Tenant isolation is enforced upstream in vector query

        # Calculate weighted overall score using live runtime weights (normalized to sum=1.0)
        w_sem = weights.get("semantic_weight", self.WEIGHT_SEMANTIC) if weights else self.WEIGHT_SEMANTIC
        w_int = weights.get("intent_weight", self.WEIGHT_INTENT) if weights else self.WEIGHT_INTENT
        w_ent = weights.get("entity_weight", self.WEIGHT_ENTITY) if weights else self.WEIGHT_ENTITY
        w_num = weights.get("numerical_weight", self.WEIGHT_NUMERICAL) if weights else self.WEIGHT_NUMERICAL
        w_ctx = weights.get("attribute_weight", self.WEIGHT_CONTEXT) if weights else self.WEIGHT_CONTEXT

        w_sum = w_sem + w_int + w_ent + w_num + w_ctx
        if w_sum > 0 and abs(w_sum - 1.0) > 0.01:
            w_sem, w_int, w_ent, w_num, w_ctx = (
                w_sem / w_sum, w_int / w_sum, w_ent / w_sum, w_num / w_sum, w_ctx / w_sum
            )

        overall_score = (
            (semantic_sim * w_sem) +
            (intent_sim * w_int) +
            (entity_sim * w_ent) +
            (numerical_sim * w_num) +
            (context_sim * w_ctx)
        )

        # Apply Freshness penalty
        overall_score *= freshness_score

        # CRITICAL OVERRIDE:
        # If critical numerical mismatch (e.g. 2024 vs 2020) or critical entity conflict exists,
        # override and cap the score so it CANNOT qualify as a valid hit!
        critical_prefixes = ("CRITICAL_", "FLAG_QUARANTINED_ENTRY")
        if any(f.startswith(critical_prefixes) for f in mismatch_flags):
            logger.warning(
                f"MultiDimAnalyzer: Critical mismatch detected ({mismatch_flags}). "
                f"Overriding semantic similarity ({semantic_sim:.4f}) to penalized score."
            )
            overall_score = min(0.35, overall_score * 0.4)

        return MultiDimScore(
            semantic_similarity=round(semantic_sim, 4),
            intent_similarity=round(intent_sim, 4),
            entity_matching=round(entity_sim, 4),
            attribute_matching=round(attribute_sim, 4),
            context_compatibility=round(context_sim, 4),
            numerical_consistency=round(numerical_sim, 4),
            freshness_score=round(freshness_score, 4),
            tenant_compatibility=round(tenant_compat, 4),
            overall_weighted_score=round(overall_score, 4),
            mismatch_flags=mismatch_flags,
        )

    def _compare_intent(self, q_intent: Optional[str], c_intent: Optional[str]) -> Tuple[float, Optional[str]]:
        if not q_intent or not c_intent or q_intent == "GENERAL" or c_intent == "GENERAL":
            return 0.85, None
        if q_intent == c_intent:
            return 1.0, None
        return 0.35, f"INTENT_DIVERGENCE: Query is {q_intent} but candidate is {c_intent}"

    def _compare_entities(self, q_entities: List[str], c_entities: List[str]) -> Tuple[float, Optional[str]]:
        if not q_entities and not c_entities:
            return 1.0, None
        if not q_entities or not c_entities:
            return 0.70, None

        set_q = {e.lower() for e in q_entities}
        set_c = {e.lower() for e in c_entities}

        intersection = set_q.intersection(set_c)
        union = set_q.union(set_c)

        jaccard = len(intersection) / len(union) if union else 1.0

        # Critical entity mismatch: Query asks about entity X, but candidate is strictly about conflicting entity Y
        if len(intersection) == 0 and len(set_q) > 0 and len(set_c) > 0:
            return 0.20, f"CRITICAL_ENTITY_MISMATCH: Query mentions {list(set_q)} but candidate mentions {list(set_c)}"

        return max(0.40, jaccard), None

    def _compare_numericals(self, q_nums: List[str], c_nums: List[str]) -> Tuple[float, Optional[str]]:
        if not q_nums and not c_nums:
            return 1.0, None

        set_q = {str(n).lower().strip() for n in q_nums}
        set_c = {str(n).lower().strip() for n in c_nums}

        if set_q == set_c:
            return 1.0, None

        # Detect year/date or pricing conflicts (e.g. 2024 vs 2020)
        years_q = {n for n in set_q if re.match(r'^(?:19|20)\d{2}$', n)}
        years_c = {n for n in set_c if re.match(r'^(?:19|20)\d{2}$', n)}

        if years_q and years_c and years_q != years_c:
            return 0.10, f"CRITICAL_NUMERICAL_MISMATCH: Temporal date conflict (Query={list(years_q)}, Candidate={list(years_c)})"

        # Percentage or price discrepancy
        intersection = set_q.intersection(set_c)
        if len(set_q) > 0 and len(intersection) == 0:
            return 0.30, f"CRITICAL_NUMERICAL_MISMATCH: Numerical conditions differ (Query={list(set_q)}, Candidate={list(set_c)})"

        ratio = len(intersection) / max(len(set_q), len(set_c))
        return max(0.40, ratio), None

    def _compare_attributes(self, q_text: str, c_text: str) -> float:
        words_q = set(q_text.split())
        words_c = set(c_text.split())
        if not words_q or not words_c:
            return 0.5
        common = words_q.intersection(words_c)
        return len(common) / len(words_q.union(words_c))

    def _compare_context_constraints(self, q_text: str, c_answer: str) -> Tuple[float, Optional[str]]:
        q_lower = q_text.lower()
        c_lower = c_answer.lower()

        # Check for temporal modifiers requiring the most recent info
        latest_modifiers = ["current", "latest", "now", "today", "present", "newest", "recently"]
        wants_latest = any(m in q_lower.split() for m in latest_modifiers)

        if wants_latest and ("deprecated" in c_lower or "obsolete" in c_lower or "archived" in c_lower):
            return 0.15, "CONSTRAINT_CONFLICT: Query requested current data but cached answer indicates deprecated/archived status"

        return 0.90, None


multi_dimensional_analyzer = MultiDimensionalAnalyzer()

