"""Limits how often one client may call an endpoint, against guessing of passwords.

The counters are in memory: that is enough for the single replica that runs today.
"""
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

LIMIT = 10
WINDOW_SECONDS = 60
_MAX_CLIENTS = 10_000

_calls: dict[str, deque[float]] = defaultdict(deque)


def client_ip(request: Request) -> str:
    """The visitor's address: behind the tunnel, only Cloudflare knows it."""
    from_cloudflare = request.headers.get("cf-connecting-ip", "").strip()
    return from_cloudflare or (request.client.host if request.client else "unknown")


def _drop_old(calls: deque[float], now: float) -> None:
    while calls and now - calls[0] >= WINDOW_SECONDS:
        calls.popleft()


async def limit_auth(request: Request) -> None:
    """FastAPI dependency for sign-in and registration."""
    now = time.monotonic()
    if len(_calls) >= _MAX_CLIENTS:
        for key in list(_calls):
            _drop_old(_calls[key], now)
            if not _calls[key]:
                del _calls[key]

    calls = _calls[client_ip(request)]
    _drop_old(calls, now)
    if len(calls) >= LIMIT:
        raise HTTPException(status_code=429, detail="Too many attempts. Please try again in a minute.")
    calls.append(now)


def reset() -> None:
    _calls.clear()
