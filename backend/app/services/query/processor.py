import re
import unicodedata
from typing import List, Tuple, Dict, Any, Optional
from app.schemas.query import NormalizedQuery
from app.services.security.privacy_gate import privacy_gate


class QueryProcessor:
    """
    Module 3: Query Processor.
    Prepares raw queries for semantic retrieval, multi-dimensional analysis,
    and vector search.
    """

    INTENT_KEYWORDS: Dict[str, List[str]] = {
        "NUMERICAL_QUERY": ["how much", "cost", "price", "fee", "rate", "percentage", "number of", "calculate", "total", "amount"],
        "COMPARISON": ["difference between", "compare", "versus", "vs", "better", "alternative to", "advantages of"],
        "PROCEDURAL": ["how to", "steps to", "guide", "procedure", "how do i", "how can i", "tutorial"],
        "DEFINITION": ["what is", "define", "meaning of", "stands for", "explain what"],
        "POLICY_RULE": ["policy", "rules", "allowed", "terms", "condition", "guideline", "eligibility", "requirement"],
        "FACTUAL_LOOKUP": ["who is", "when did", "where is", "which is", "what year", "date of"],
    }

    ENTITY_PATTERN = re.compile(r'\b[A-Z][a-zA-Z0-9_-]+(?:\s+[A-Z][a-zA-Z0-9_-]+)*\b')
    # Numerical pattern: currency, percentages, 4-digit years, units, or plain numbers
    NUMERICAL_PATTERN = re.compile(
        r'(?:\$\d+(?:\.\d+)?|\d+(?:\.\d+)?%|\b\d{4}\b|\b\d+(?:\.\d+)?\s*(?:usd|eur|inr|gbp|tokens|days|months|years|hours|minutes|seconds)\b|\b\d+\b)',
        re.IGNORECASE
    )

    STOPWORDS_START = {
        "How", "What", "Why", "Where", "When", "Who", "Can", "Could", "Is", "Are",
        "The", "If", "Does", "In", "On", "At", "For", "To", "With", "By", "From"
    }

    @classmethod
    def clean_text(cls, text: str) -> str:
        """Removes control characters, tabs, and duplicate whitespaces."""
        if not text:
            return ""
        # Normalize unicode NFKD and strip accents/diacritics
        nfkd = unicodedata.normalize("NFKD", text)
        ascii_text = nfkd.encode("ascii", "ignore").decode("utf-8")
        # Collapse multiple spaces into single space
        cleaned = re.sub(r'[ \t]+', ' ', ascii_text).strip()
        return cleaned

    @classmethod
    def normalize_text(cls, text: str) -> str:
        """Lowercases and cleans punctuation for consistent indexing."""
        cleaned = cls.clean_text(text)
        lowered = cleaned.lower()
        # Normalize quotes and dashes
        lowered = re.sub(r'[\u2018\u2019]', "'", lowered)
        lowered = re.sub(r'[\u201c\u201d]', '"', lowered)
        lowered = re.sub(r'[\u2013\u2014]', '-', lowered)
        return lowered

    @classmethod
    def extract_intent(cls, normalized_text: str) -> str:
        """Identifies primary query intent using keyword heuristic patterns."""
        for intent, keywords in cls.INTENT_KEYWORDS.items():
            for kw in keywords:
                if kw in normalized_text:
                    return intent
        return "GENERAL"

    @classmethod
    def extract_entities(cls, original_text: str) -> List[str]:
        """Extracts named candidate entities (proper nouns, title-cased entities)."""
        matches = cls.ENTITY_PATTERN.findall(original_text)
        entities = [m for m in matches if m not in cls.STOPWORDS_START]
        return list(dict.fromkeys(entities))

    @classmethod
    def extract_numerical_values(cls, text: str) -> List[str]:
        """Extracts dates, currency amounts, percentages, quantities."""
        matches = cls.NUMERICAL_PATTERN.findall(text)
        return list(dict.fromkeys(matches))

    @classmethod
    def process(cls, raw_query: str, mask_pii: bool = True) -> NormalizedQuery:
        """
        Executes full preprocessing pipeline:
        1. Privacy Gate check (PII detection & masking if enabled).
        2. Text cleaning & normalization.
        3. Intent classification.
        4. Entity & Numerical constraint extraction.
        """
        # Step 1: Privacy gate
        if mask_pii:
            masked_query, has_pii, _ = privacy_gate.detect_and_mask_pii(raw_query)
            effective_query = masked_query if has_pii else raw_query
        else:
            masked_query, has_pii = raw_query, False
            effective_query = raw_query
        cleaned = cls.clean_text(effective_query)
        normalized = cls.normalize_text(cleaned)

        # Step 3: Intent & Context
        intent = cls.extract_intent(normalized)
        entities = cls.extract_entities(cleaned)
        numericals = cls.extract_numerical_values(cleaned)

        return NormalizedQuery(
            raw_query=raw_query,
            cleaned_query=cleaned,
            normalized_query=normalized,
            intent=intent,
            entities=entities,
            numerical_values=numericals,
            pii_detected=has_pii,
            masked_query=masked_query if has_pii else None,
            embedding=None,
        )


query_processor = QueryProcessor()
