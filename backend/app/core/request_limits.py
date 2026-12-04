"""Bound public authentication and compute-intensive requests per worker."""

from __future__ import annotations

from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import Request
from starlette.responses import JSONResponse


_limits = {
    "/api/auth/login": 12,
    "/api/auth/signup": 8,
    "/api/auth/demo-login": 8,
    "/api/predict": 60,
    "/api/predict/preview": 30,
    "/api/datasets/profile": 12,
    "/api/datasets/upload-analyze": 5,
    "/api/transactions/seed": 5,
    "/api/monitoring/retrain": 3,
}
_window = 60
_clients: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_lock = Lock()


def check_request_limit(request: Request) -> JSONResponse | None:
    path = request.url.path.rstrip("/")
    if request.method != "POST" or path not in _limits:
        return None

    client = request.client.host if request.client else "unknown"
    now = monotonic()
    cutoff = now - _window
    with _lock:
        for key in [key for key, entries in _clients.items() if entries[-1] <= cutoff]:
            del _clients[key]
        key = (path, client)
        if key not in _clients and len(_clients) >= 4096:
            return _limited()
        entries = _clients[key]
        while entries and entries[0] <= cutoff:
            entries.popleft()
        if len(entries) >= _limits[path]:
            return _limited()
        entries.append(now)
    return None


def _limited() -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests. Try again shortly."},
        headers={"Retry-After": str(_window)},
    )
