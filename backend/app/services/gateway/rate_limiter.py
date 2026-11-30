import time
from collections import defaultdict
from typing import Dict, List
from fastapi import HTTPException, status
from app.core.config import settings


class InMemoryRateLimiter:
    """
    Sliding-window in-memory rate limiter per client key (IP, Tenant, or User).
    Pre-configured for local/monolithic mode, with clean fallback interface.
    """
    def __init__(self, requests_per_minute: int = settings.RATE_LIMIT_REQUESTS_PER_MINUTE):
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        self._history: Dict[str, List[float]] = defaultdict(list)

    def is_rate_limited(self, client_key: str) -> bool:
        now = time.time()
        window_start = now - self.window_seconds

        # Clean old timestamps
        timestamps = [t for t in self._history[client_key] if t > window_start]
        self._history[client_key] = timestamps

        if len(timestamps) >= self.requests_per_minute:
            return True

        self._history[client_key].append(now)
        return False

    def check_rate_limit(self, client_key: str):
        if self.is_rate_limited(client_key):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Maximum {self.requests_per_minute} requests per minute allowed.",
            )


rate_limiter = InMemoryRateLimiter()
