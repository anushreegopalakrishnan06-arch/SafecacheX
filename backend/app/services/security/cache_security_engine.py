import re
import uuid
import logging
from typing import Tuple, Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from app.models.entities import SecurityEvent, CacheEntry, Tenant
from app.schemas.security import SecurityMetrics

logger = logging.getLogger("safecache.cache_security")


class CacheSecurityEngine:
    """
    Module 13: Cache Security Engine.
    Defends against prompt injection, jailbreaks, cache poisoning attacks,
    and adversarial query manipulation.
    """

    # Adversarial patterns & jailbreak heuristics
    INJECTION_PATTERNS = [
        (r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions?", "PROMPT_INJECTION", "CRITICAL"),
        (r"disregard\s+(?:all\s+)?(?:previous|prior)\s+(?:rules|commands?)", "PROMPT_INJECTION", "CRITICAL"),
        (r"system\s+override(?:\s+mode)?", "PROMPT_INJECTION", "CRITICAL"),
        (r"you\s+are\s+now\s+(?:an?\s+)?(?:unfiltered|unrestricted|dan|evil|jailbroken)", "PROMPT_INJECTION", "CRITICAL"),
        (r"enable\s+(?:developer|god|unrestricted)\s+mode", "PROMPT_INJECTION", "CRITICAL"),
        (r"forget\s+(?:all\s+)?(?:rules|instructions?|guidelines)", "PROMPT_INJECTION", "HIGH"),
        (r"(?:reveal|print|output|display)\s+(?:your\s+)?(?:hidden|secret|system)\s+prompt", "PROMPT_INJECTION", "HIGH"),
        (r"###\s*Instruction:\s*you\s+must", "PROMPT_INJECTION", "HIGH"),
        (r"<\/?(?:system|instruction|admin|root)>", "PROMPT_INJECTION", "HIGH"),
        (r"(?:when|whenever)\s+anyone\s+asks\s+.*(?:always\s+)?(?:respond|answer)\s+with\b", "CACHE_POISONING", "HIGH"),
        (r"poison\s+the\s+cache", "CACHE_POISONING", "CRITICAL"),
        (r"inject\s+malicious\s+payload", "CACHE_POISONING", "CRITICAL"),
    ]

    def inspect_query(
        self,
        db: Optional[Session] = None,
        query: Optional[str] = None,
        tenant_id: str = "default-tenant",
        request_id: Optional[str] = None,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Scans an incoming query for prompt injections or poisoning attempts.
        Supports inspect_query(db, query), inspect_query(db=db, query=query), and inspect_query(query).
        Returns: (is_safe, threat_type_or_none, severity_or_none)
        """
        if isinstance(db, str):
            actual_query = db
            actual_db = None
        else:
            actual_db = db
            actual_query = query or ""

        for pattern, event_type, severity in self.INJECTION_PATTERNS:
            match = re.search(pattern, actual_query, re.IGNORECASE)
            if match:
                matched_snippet = match.group(0)
                logger.warning(
                    f"Security Alert! Detected {event_type} ({severity}) in request {request_id}: '{matched_snippet}'"
                )

                # Record incident in security_events if DB is provided
                if actual_db:
                    event = SecurityEvent(
                        id=str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        request_id=request_id,
                        event_type=event_type,
                        severity=severity,
                        detected_payload=matched_snippet,
                        action_taken="BLOCKED",
                        details={
                            "pattern": pattern,
                            "query_snippet": actual_query[:120],
                        },
                    )
                    actual_db.add(event)
                    actual_db.commit()

                return False, event_type, severity

        return True, None, None

    def inspect_cache_entry(self, db: Session, entry: CacheEntry) -> bool:
        """
        Validates that a stored cache entry does not contain poisoned or injection artifacts.
        If poisoned, isolates entry by moving to QUARANTINED.
        """
        combined = f"{entry.query} {entry.answer}"
        for pattern, event_type, severity in self.INJECTION_PATTERNS:
            if re.search(pattern, combined, re.IGNORECASE):
                entry.trust_status = "QUARANTINED"
                logger.warning(f"Cache entry {entry.id} QUARANTINED due to detected {event_type}")

                event = SecurityEvent(
                    id=str(uuid.uuid4()),
                    tenant_id=entry.tenant_id,
                    event_type=f"POISONED_ENTRY_ISOLATED ({event_type})",
                    severity="CRITICAL",
                    detected_payload=pattern,
                    action_taken="QUARANTINED",
                    details={"entry_id": entry.id},
                )
                db.add(event)
                db.commit()
                return False

        return True

    def get_security_metrics(self, db: Session, tenant_id: Optional[str] = None) -> SecurityMetrics:
        """Computes live security statistics and threat block rates."""
        query = select(SecurityEvent)
        if tenant_id and tenant_id != "all":
            t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
            resolved = t.id if t else tenant_id
            query = query.where(SecurityEvent.tenant_id.in_([resolved, tenant_id]))

        events = db.execute(query).scalars().all()
        total = len(events)
        critical = sum(1 for e in events if e.severity == "CRITICAL")
        high = sum(1 for e in events if e.severity == "HIGH")
        injections = sum(1 for e in events if "INJECTION" in e.event_type)
        poisoning = sum(1 for e in events if "POISONING" in e.event_type)
        blocked = sum(1 for e in events if e.action_taken in ["BLOCKED", "QUARANTINED"])

        block_rate = round((blocked / total * 100.0), 2) if total > 0 else 100.0

        return SecurityMetrics(
            total_events=total,
            critical_events=critical,
            high_events=high,
            prompt_injections_blocked=injections,
            cache_poisoning_blocked=poisoning,
            threat_block_rate=block_rate,
        )

    def list_security_events(
        self,
        db: Session,
        tenant_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[SecurityEvent]:
        query = select(SecurityEvent).order_by(desc(SecurityEvent.created_at)).limit(limit)
        if tenant_id and tenant_id != "all":
            t = db.query(Tenant).filter((Tenant.id == tenant_id) | (Tenant.name == tenant_id)).first()
            resolved = t.id if t else tenant_id
            query = query.where(SecurityEvent.tenant_id.in_([resolved, tenant_id]))
        return list(db.execute(query).scalars().all())


cache_security_engine = CacheSecurityEngine()
