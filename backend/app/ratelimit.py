import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request
from . import config


def client_ip(request: Request) -> str:
    if config.TRUST_PROXY:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimiter:
    """In-memory sliding-window limiter (per process). Use Redis for multi-instance deployments."""

    def __init__(self, limit_getter, name: str, window: int = 60):
        self.limit_getter, self.name, self.window = limit_getter, name, window
        self.hits: dict[str, deque] = defaultdict(deque)

    def __call__(self, request: Request):
        key, t = client_ip(request), time.monotonic()
        q = self.hits[key]
        while q and t - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit_getter():
            raise HTTPException(429, "Rate limit exceeded. Please slow down.", headers={"Retry-After": str(self.window)})
        q.append(t)

    def reset(self):
        self.hits.clear()


general_limiter = RateLimiter(lambda: config.RATE_LIMIT, "general")
scan_limiter = RateLimiter(lambda: config.SCAN_RATE_LIMIT, "scan")
auth_limiter = RateLimiter(lambda: config.AUTH_RATE_LIMIT, "auth")
