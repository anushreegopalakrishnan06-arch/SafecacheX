import re
from typing import Tuple, List, Dict, Any, Optional
import logging

logger = logging.getLogger("safecache.privacy_gate")

# Precompiled regex patterns for common sensitive information / PII
PATTERNS = {
    "EMAIL": re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
    "PHONE": re.compile(r'\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'),
    "CREDIT_CARD": re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b|\b\d{15,16}\b'),
    "SSN": re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
    "API_KEY": re.compile(r'\b(?:sk-[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z-_]{35}|ghp_[a-zA-Z0-9]{36})\b'),
}


class PrivacyGateService:
    """
    Module 2: Privacy & Security Gate.
    - Inspects incoming queries for PII / sensitive credentials.
    - Masks PII so sensitive details are not retained or leaked in vector cache.
    - Enforces tenant isolation to guarantee no cross-tenant cache exposure.
    """

    @classmethod
    def detect_and_mask_pii(cls, text: str) -> Tuple[str, bool, List[Dict[str, Any]]]:
        """
        Scans text for sensitive patterns.
        Returns: (masked_text, has_pii, detected_items)
        """
        masked = text
        detected_items = []
        has_pii = False

        for pii_type, pattern in PATTERNS.items():
            matches = list(pattern.finditer(masked))
            if matches:
                has_pii = True
                for match in reversed(matches):
                    val = match.group(0)
                    detected_items.append({"type": pii_type, "length": len(val)})
                    # Replace with a safe placeholder tag
                    start, end = match.span()
                    masked = masked[:start] + f"[{pii_type}_REDACTED]" + masked[end:]

        if has_pii:
            logger.warning(f"PrivacyGate: Sensitive data detected and masked: {len(detected_items)} instances.")

        return masked, has_pii, detected_items

    @classmethod
    def validate_tenant_boundary(
        cls,
        request_tenant_id: str,
        cached_entry_tenant_id: str,
        request_user_id: Optional[str] = None,
        cached_entry_user_id: Optional[str] = None,
    ) -> bool:
        """
        Strict tenant isolation check.
        Ensures a cached response belongs strictly to the same tenant.
        """
        if not request_tenant_id or not cached_entry_tenant_id:
            return False

        if request_tenant_id != cached_entry_tenant_id:
            logger.warning(
                f"Tenant boundary violation: Request tenant '{request_tenant_id}' "
                f"attempted to access cache of tenant '{cached_entry_tenant_id}'"
            )
            return False

        return True


privacy_gate = PrivacyGateService()
