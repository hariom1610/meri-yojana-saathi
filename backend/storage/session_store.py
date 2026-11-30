"""Ephemeral active-call session store with 30-minute TTL (Redis-compatible interface)."""

from __future__ import annotations

import time
from typing import Optional
from backend.models import CallSession


class SessionStore:
    """In-memory TTL store for zero-dependency prototype; swap with Redis at Finale."""

    def __init__(self, ttl_minutes: int = 30):
        self.ttl_seconds = ttl_minutes * 60
        self._store: dict[str, tuple[float, CallSession]] = {}

    def save(self, session: CallSession) -> None:
        expires_at = time.time() + self.ttl_seconds
        self._store[session.session_id] = (expires_at, session)

    def get(self, session_id: str) -> Optional[CallSession]:
        entry = self._store.get(session_id)
        if not entry:
            return None
        expires_at, session = entry
        if time.time() > expires_at:
            self._store.pop(session_id, None)
            return None
        return session

    def delete(self, session_id: str) -> None:
        self._store.pop(session_id, None)

    def delete_by_phone_hash(self, phone_hash: str) -> int:
        to_delete = [
            sid for sid, (_, sess) in self._store.items()
            if sess.phone_hash == phone_hash
        ]
        for sid in to_delete:
            self._store.pop(sid, None)
        return len(to_delete)

    def purge_expired(self) -> int:
        now = time.time()
        expired = [sid for sid, (exp, _) in self._store.items() if now > exp]
        for sid in expired:
            self._store.pop(sid, None)
        return len(expired)
