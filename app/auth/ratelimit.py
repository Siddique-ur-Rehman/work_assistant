import time
from collections import defaultdict

from fastapi import HTTPException


class RateLimiter:
    """Allows max_calls per window (seconds) for each key. In memory, so one server process only."""

    def __init__(self, max_calls, window):
        self.max_calls = max_calls
        self.window = window
        self.calls = defaultdict(list)

    def _recent(self, key):
        cutoff = time.time() - self.window
        self.calls[key] = [t for t in self.calls[key] if t > cutoff]
        return self.calls[key]

    def check(self, key):
        if len(self._recent(key)) >= self.max_calls:
            raise HTTPException(status_code=429, detail="Too many attempts. Please wait and try again.")

    def hit(self, key):
        self._recent(key).append(time.time())

    def reset(self, key):
        self.calls.pop(key, None)


login_limiter = RateLimiter(max_calls=5, window=15 * 60)     # 5 failures per 15 minutes
signup_limiter = RateLimiter(max_calls=10, window=60 * 60)   # 10 sign-ups per hour per IP