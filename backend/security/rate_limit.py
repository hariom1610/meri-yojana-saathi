"""Per-caller daily call limiter (5 calls/day) and call duration / token budget caps."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone


class CallRateLimiter:
    def __init__(self, max_calls_per_day: int = 5):
        self.max_calls_per_day = max_calls_per_day
        self._daily_counts: dict[tuple[str, str], int] = defaultdict(int)

    def check_and_increment(self, phone_hash: str) -> tuple[bool, int]:
        """Returns (allowed, calls_used_today)."""
        today = date.today().isoformat()
        key = (phone_hash, today)
        current = self._daily_counts[key]
        if current >= self.max_calls_per_day:
            return False, current
        self._daily_counts[key] = current + 1
        return True, current + 1

    def get_usage(self, phone_hash: str) -> int:
        today = date.today().isoformat()
        return self._daily_counts.get((phone_hash, today), 0)

    def reset_for_phone(self, phone_hash: str) -> None:
        today = date.today().isoformat()
        self._daily_counts.pop((phone_hash, today), None)


def check_call_caps(
    started_at_iso: str,
    tokens_used: int,
    max_seconds: int = 360,
    max_tokens: int = 4000,
) -> tuple[bool, str | None]:
    """Verify 6-minute call duration and 4,000-token budget guardrails."""
    try:
        started = datetime.fromisoformat(started_at_iso)
        elapsed = (datetime.now(timezone.utc) - started).total_seconds()
    except Exception:
        elapsed = 0.0

    if elapsed > max_seconds:
        return False, "6_minute_cap_reached"
    if tokens_used >= max_tokens:
        return False, "4000_token_cap_reached"
    return True, None
