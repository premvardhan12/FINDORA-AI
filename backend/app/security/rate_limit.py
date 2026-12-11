
"""In-memory sliding-window rate limiter for API and upload protection."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter keyed by client IP + bucket."""

    CLEANUP_INTERVAL_SECONDS = 300

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._windows: dict[str, int] = {}
        self._last_cleanup = time.monotonic()

    def _cleanup(self, now: float) -> None:
        """Remove expired request records and inactive keys."""
        if now - self._last_cleanup < self.CLEANUP_INTERVAL_SECONDS:
            return

        for key in list(self._events):
            window = self._windows.get(key, 60)
            q = self._events[key]
            cutoff = now - window

            while q and q[0] < cutoff:
                q.popleft()

            if not q:
                self._events.pop(key, None)
                self._windows.pop(key, None)

        self._last_cleanup = now

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        if limit <= 0 or window_seconds <= 0:
            raise ValueError("limit and window_seconds must be positive")

        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            self._cleanup(now)

            q = self._events[key]
            self._windows[key] = window_seconds

            while q and q[0] < cutoff:
                q.popleft()

            if len(q) >= limit:
                retry_after = max(
                    1, int(window_seconds - (now - q[0]))
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please slow down and try again.",
                    headers={"Retry-After": str(retry_after)},
                )

            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()
            self._windows.clear()
            self._last_cleanup = time.monotonic()


rate_limiter = SlidingWindowRateLimiter()


def get_client_ip(request: Request) -> str:
    """Use the client address resolved by the ASGI server's proxy middleware."""
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
