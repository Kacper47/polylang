from decimal import Decimal

from app.api.deps import get_limiter, get_settings
from app.config import Settings
from app.generation import CallRecord, CallStatus
from app.main import app
from app.ratelimit import SlidingWindowLimiter
from app.repository import estimate_cost

BODY = {"learn_language": "de", "translation_language": "pl", "context": "kawiarnia", "count": 2}


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_sliding_window():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(limit=2, window_seconds=60, clock=clock)
    assert limiter.hit("a") is None
    assert limiter.hit("a") is None
    assert limiter.hit("a") == 61  # full; next slot after the window
    assert limiter.hit("b") is None  # other IPs are independent
    clock.now += 60
    assert limiter.hit("a") is None


def test_per_ip_limit_returns_429_with_retry_after(client):
    app.dependency_overrides[get_limiter] = lambda: limiter
    limiter = SlidingWindowLimiter(limit=2, window_seconds=3600)
    assert client.post("/api/sets", json=BODY).status_code == 201
    assert client.post("/api/sets", json=BODY).status_code == 201
    response = client.post("/api/sets", json=BODY)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"
    assert int(response.headers["Retry-After"]) > 0


def test_invalid_requests_do_not_use_the_limit(client):
    limiter = SlidingWindowLimiter(limit=1, window_seconds=3600)
    app.dependency_overrides[get_limiter] = lambda: limiter
    assert client.post("/api/sets", json={**BODY, "count": 99}).status_code == 422
    assert client.post("/api/sets", json=BODY).status_code == 201


def test_ip_is_taken_from_x_forwarded_for_only_behind_trusted_proxy(client):
    """TestClient is not a trusted proxy here, so a spoofed header must not reset the limit."""
    limiter = SlidingWindowLimiter(limit=1, window_seconds=3600)
    app.dependency_overrides[get_limiter] = lambda: limiter
    assert client.post("/api/sets", json=BODY, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 201
    response = client.post("/api/sets", json=BODY, headers={"X-Forwarded-For": "2.2.2.2"})
    assert response.status_code == 429


def test_daily_global_limit(client):
    app.dependency_overrides[get_settings] = lambda: Settings(daily_generation_limit=2)
    assert client.post("/api/sets", json=BODY).status_code == 201
    assert client.post("/api/sets", json=BODY).status_code == 201
    response = client.post("/api/sets", json=BODY)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "DAILY_LIMIT_REACHED"


def test_cost_estimate_uses_configured_prices():
    settings = Settings(llm_price_input_per_mtok=0.10, llm_price_output_per_mtok=0.40)
    call = CallRecord("gemini", "m", CallStatus.OK, 1_000, 500, 10)
    assert estimate_cost(call, settings) == Decimal("0.000300")
