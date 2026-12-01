import re
import logging
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.entities import ModelRegistry
from app.schemas.router import ModelCategory, ModelInfo, RoutingDecision
from app.schemas.query import NormalizedQuery

logger = logging.getLogger("safecache.model_router")


class ModelRouter:
    """
    Module 8: Adaptive Model Router.
    Selects the most cost-effective and capable LLM based on:
    - Query complexity analysis
    - Task type & intent
    - Model availability and fallback chains
    - Dollar token budget
    """

    DEFAULT_MODELS = [
        {
            "model_name": "gemini-1.5-flash",
            "provider": "google",
            "category": ModelCategory.CHEAP.value,
            "cost_per_1k_input_tokens": 0.000075,
            "cost_per_1k_output_tokens": 0.00030,
            "max_tokens": 8192,
            "is_available": True,
            "is_active": True,
            "priority": 1,
            "capabilities": ["summarization", "extraction", "general_qa", "fast"],
        },
        {
            "model_name": "gemini-1.5-pro",
            "provider": "google",
            "category": ModelCategory.POWERFUL.value,
            "cost_per_1k_input_tokens": 0.00125,
            "cost_per_1k_output_tokens": 0.0050,
            "max_tokens": 32768,
            "is_available": True,
            "is_active": True,
            "priority": 1,
            "capabilities": ["complex_reasoning", "multi_step_analysis", "architecture", "coding"],
        },
        {
            "model_name": "local-fallback",
            "provider": "local",
            "category": ModelCategory.LOCAL.value,
            "cost_per_1k_input_tokens": 0.0,
            "cost_per_1k_output_tokens": 0.0,
            "max_tokens": 2048,
            "is_available": True,
            "is_active": True,
            "priority": 1,
            "capabilities": ["offline", "zero_cost", "deterministic"],
        },
    ]

    def init_registry(self, db: Session):
        """Ensures default models are seeded in the database."""
        for m in self.DEFAULT_MODELS:
            stmt = select(ModelRegistry).where(ModelRegistry.model_name == m["model_name"])
            existing = db.execute(stmt).scalar_one_or_none()
            if not existing:
                entry = ModelRegistry(
                    model_name=m["model_name"],
                    provider=m["provider"],
                    category=m["category"],
                    cost_per_1k_input_tokens=m["cost_per_1k_input_tokens"],
                    cost_per_1k_output_tokens=m["cost_per_1k_output_tokens"],
                    max_tokens=m["max_tokens"],
                    is_available=m["is_available"],
                    is_active=m["is_active"],
                    priority=m["priority"],
                    capabilities=m["capabilities"],
                )
                db.add(entry)
        db.commit()

    def get_models(self, db: Session, active_only: bool = True) -> List[ModelRegistry]:
        """Returns all models from the registry."""
        self.init_registry(db)
        query = select(ModelRegistry)
        if active_only:
            query = query.where(ModelRegistry.is_active == True)
        return list(db.execute(query.order_by(ModelRegistry.priority.asc())).scalars().all())

    def analyze_complexity(self, query: NormalizedQuery) -> Tuple[float, str]:
        """
        Analyzes syntactic depth, reasoning markers, length, and code blocks
        to produce a continuous complexity score in [0.0, 1.0].
        """
        text = query.raw_query
        words = text.split()
        score = 0.0
        reasons = []

        # 1. Length factor
        if len(words) > 80:
            score += 0.35
            reasons.append(f"Extended query length ({len(words)} words)")
        elif len(words) > 35:
            score += 0.20
            reasons.append(f"Moderate query length ({len(words)} words)")

        # 2. Reasoning & Deep Analysis Keywords
        reasoning_patterns = [
            r"\bcompare\b", r"\bcontrast\b", r"\bdifference between\b",
            r"\banalyze\b", r"\bevaluate\b", r"\bassess\b",
            r"\barchitect\b", r"\btrade-?offs?\b", r"\bpros and cons\b",
            r"\bstep-by-step\b", r"\bwhy does\b", r"\bexplain how\b",
            r"\bmathematical\b", r"\bcalculate\b", r"\bproof\b"
        ]
        matched_keywords = []
        for p in reasoning_patterns:
            hit = re.search(p, text, re.IGNORECASE)
            if hit:
                kw = hit.group(0).lower()
                if kw not in matched_keywords:
                    matched_keywords.append(kw)
        if len(matched_keywords) >= 2:
            score += 0.40
            reasons.append(f"Multiple multi-step reasoning triggers ({', '.join(matched_keywords[:3])})")
        elif len(matched_keywords) == 1:
            score += 0.25
            reasons.append(f"Analytical reasoning trigger ({matched_keywords[0]})")

        # 3. Code & Technical formatting
        if "```" in text or "def " in text or "class " in text or "function(" in text:
            score += 0.35
            reasons.append("Code syntax or programming block detected")

        # 4. Intent from QueryProcessor
        if query.intent == "COMPARISON":
            score += 0.25
            reasons.append("Comparative intent structure")
        elif query.intent == "GENERAL" and len(words) < 15:
            score = max(0.1, score - 0.15)

        complexity = min(1.0, max(0.05, score))
        reason_str = "; ".join(reasons) if reasons else "Standard direct query"
        return round(complexity, 2), reason_str

    def route_query(
        self,
        db: Session,
        query: NormalizedQuery,
        routing_mode: str = "auto",
        forced_model: Optional[str] = None,
        force_local: bool = False,
        complexity_threshold: float = 0.55,
    ) -> RoutingDecision:
        """
        Executes routing algorithm and produces RoutingDecision.
        """
        models = self.get_models(db, active_only=True)
        model_map = {m.model_name: m for m in models}

        # 1. Manual override mode
        if routing_mode == "manual" and forced_model:
            target = model_map.get(forced_model)
            if target:
                cat = ModelCategory(target.category)
                return RoutingDecision(
                    selected_model=target.model_name,
                    category=cat,
                    provider=target.provider,
                    reason=f"Manual user selection: {target.model_name}",
                    complexity_score=0.5,
                    estimated_cost=self._estimate_cost(query.raw_query, target),
                    fallback_models=[m.model_name for m in models if m.model_name != target.model_name],
                )

        # 2. Forced Local execution for private workloads
        if force_local:
            local_models = [m for m in models if m.category == ModelCategory.LOCAL.value and m.is_available]
            chosen = local_models[0] if local_models else models[-1]
            return RoutingDecision(
                selected_model=chosen.model_name,
                category=ModelCategory.LOCAL,
                provider=chosen.provider,
                reason="Local privacy boundary enforced",
                complexity_score=0.1,
                estimated_cost=0.0,
                fallback_models=[],
            )

        # 3. Automated complexity-based adaptive routing
        complexity, reason = self.analyze_complexity(query)

        # Thresholds: >= complexity_threshold selects Powerful LLM; otherwise Cheap LLM
        if complexity >= complexity_threshold:
            desired_category = ModelCategory.POWERFUL
            category_reason = f"High complexity score ({complexity:.2f} >= {complexity_threshold:.2f}) requiring advanced reasoning: {reason}"
        else:
            desired_category = ModelCategory.CHEAP
            category_reason = f"Low complexity score ({complexity:.2f} < {complexity_threshold:.2f}) suitable for cost-optimized LLM: {reason}"

        # Find best available model in desired category
        matching = [m for m in models if m.category == desired_category.value and m.is_available]
        if not matching:
            # Fallback to any available online model or local
            matching = [m for m in models if m.is_available]
            chosen = matching[0] if matching else self._get_default_model_obj()
            category_reason = f"{category_reason} ({desired_category.value} tier currently OFFLINE; routed to '{chosen.model_name}')"
        else:
            chosen = matching[0]
        cat_enum = ModelCategory(chosen.category)

        # Construct fallback chain
        fallbacks = [m.model_name for m in models if m.model_name != chosen.model_name and m.is_available]

        est_cost = self._estimate_cost(query.raw_query, chosen)

        logger.info(f"ModelRouter: Routed query to '{chosen.model_name}' ({cat_enum.value}). Reason: {category_reason}")

        return RoutingDecision(
            selected_model=chosen.model_name,
            category=cat_enum,
            provider=chosen.provider,
            reason=category_reason,
            complexity_score=complexity,
            estimated_cost=est_cost,
            fallback_models=fallbacks,
        )

    def _estimate_cost(self, query_text: str, model: Any) -> float:
        """Estimates cost based on token length and model pricing."""
        input_tokens = max(10, int(len(query_text.split()) * 1.3))
        est_output_tokens = 250  # Typical expected response length
        input_cost = (input_tokens / 1000.0) * getattr(model, "cost_per_1k_input_tokens", 0.0)
        output_cost = (est_output_tokens / 1000.0) * getattr(model, "cost_per_1k_output_tokens", 0.0)
        return round(input_cost + output_cost, 6)

    def _get_default_model_obj(self):
        class DefaultModel:
            model_name = "gemini-1.5-flash"
            category = "cheap"
            provider = "google"
            cost_per_1k_input_tokens = 0.000075
            cost_per_1k_output_tokens = 0.00030
        return DefaultModel()


model_router = ModelRouter()
