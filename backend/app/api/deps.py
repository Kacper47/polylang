from fastapi import Request

from app.config import Settings, get_settings
from app.db import get_session
from app.llm.base import LlmProvider
from app.ratelimit import SlidingWindowLimiter


def get_provider(request: Request) -> LlmProvider:
    """Created once at startup (see app.main); overridable in tests."""
    return request.app.state.provider


def get_limiter(request: Request) -> SlidingWindowLimiter:
    return request.app.state.limiter


def client_ip(request: Request) -> str:
    """The real client address.

    Behind the Next.js proxy the TCP peer is the web container. Uvicorn replaces
    it with the X-Forwarded-For value only when the peer is in FORWARDED_ALLOW_IPS,
    so a browser cannot spoof the header (see docker-compose.yml).
    """
    return request.client.host if request.client else "unknown"


__all__ = ["Settings", "client_ip", "get_limiter", "get_provider", "get_session", "get_settings"]
