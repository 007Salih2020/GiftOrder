"""Rate limiting via slowapi (Limiter)."""
from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

# Single shared limiter instance. Routes import this and apply decorators
# referencing settings.RATE_LIMIT_ORDER / RATE_LIMIT_ADMIN at request time.
limiter = Limiter(key_func=get_remote_address, default_limits=[])
