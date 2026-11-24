"""In-Memory Rate Limiter for Authentication Endpoints

Protects against brute-force login attempts using a sliding timestamp window.
"""
import time
from collections import defaultdict
from typing import Dict, List, Tuple
from ..config import settings


class LoginRateLimiter:
    def __init__(self, max_attempts: int = 5, window_seconds: int = 60):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        # Maps key (ip or ip:username) -> list of failure timestamps
        self._failures: Dict[str, List[float]] = defaultdict(list)

    def _cleanup(self, key: str, now: float) -> None:
        """Removes timestamps outside the current sliding window."""
        cutoff = now - self.window_seconds
        self._failures[key] = [t for t in self._failures[key] if t > cutoff]

    def is_rate_limited(self, ip_address: str, username: str) -> Tuple[bool, int]:
        """Checks if either the IP or the specific username has exceeded maximum failed attempts.
        
        Returns:
            Tuple[bool, int]: (is_limited, retry_after_seconds)
        """
        now = time.time()
        keys = [f"ip:{ip_address}", f"user:{username.lower().strip()}"]
        
        for key in keys:
            self._cleanup(key, now)
            if len(self._failures[key]) >= self.max_attempts:
                oldest = self._failures[key][0]
                retry_after = max(1, int(self.window_seconds - (now - oldest)))
                return True, retry_after
        
        return False, 0

    def record_failure(self, ip_address: str, username: str) -> None:
        """Records a failed login attempt for the IP and username."""
        now = time.time()
        for key in [f"ip:{ip_address}", f"user:{username.lower().strip()}"]:
            self._cleanup(key, now)
            self._failures[key].append(now)

    def clear(self, ip_address: str, username: str) -> None:
        """Clears failure records on successful login."""
        self._failures.pop(f"ip:{ip_address}", None)
        self._failures.pop(f"user:{username.lower().strip()}", None)

    def reset_all(self) -> None:
        """Resets all tracking (primarily for test environments)."""
        self._failures.clear()


login_rate_limiter = LoginRateLimiter(
    max_attempts=settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS,
    window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS,
)
