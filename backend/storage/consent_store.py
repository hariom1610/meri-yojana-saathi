"""Consent-gated SQLite persistence (Postgres-ready interface) with 90-day TTL & right to erasure."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional
from backend.models import CallSession


class ConsentStore:
    """Stores caller state ONLY when consent_given is True. Zero audio or raw phone numbers stored."""

    def __init__(self, db_path: Path, retention_days: int = 90):
        self.db_path = Path(db_path)
        self.retention_days = retention_days
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS consented_records (
                    phone_hash TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    language TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    slots_json TEXT NOT NULL,
                    checklist_json TEXT NOT NULL,
                    schemes_json TEXT NOT NULL,
                    kiosk_json TEXT,
                    updated_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def persist_if_consented(self, session: CallSession) -> bool:
        """Save minimal structured fields ONLY if caller gave explicit consent."""
        if session.consent_given is not True:
            return False

        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=self.retention_days)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO consented_records (
                    phone_hash, session_id, language, stage,
                    slots_json, checklist_json, schemes_json, kiosk_json,
                    updated_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(phone_hash) DO UPDATE SET
                    session_id=excluded.session_id,
                    language=excluded.language,
                    stage=excluded.stage,
                    slots_json=excluded.slots_json,
                    checklist_json=excluded.checklist_json,
                    schemes_json=excluded.schemes_json,
                    kiosk_json=excluded.kiosk_json,
                    updated_at=excluded.updated_at,
                    expires_at=excluded.expires_at
                """,
                (
                    session.phone_hash,
                    session.session_id,
                    session.language,
                    session.stage.value,
                    session.slots.model_dump_json(),
                    json.dumps([d.model_dump() for d in session.checklist]),
                    json.dumps([s.model_dump() for s in session.matched_schemes]),
                    json.dumps(session.selected_kiosk) if session.selected_kiosk else None,
                    now.isoformat(),
                    expires.isoformat(),
                ),
            )
            conn.commit()
        return True

    def load_by_phone_hash(self, phone_hash: str) -> Optional[dict[str, Any]]:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM consented_records WHERE phone_hash = ? AND expires_at > ?",
                (phone_hash, now_iso),
            ).fetchone()
        if not row:
            return None
        return {
            "phone_hash": row["phone_hash"],
            "session_id": row["session_id"],
            "language": row["language"],
            "stage": row["stage"],
            "slots": json.loads(row["slots_json"]),
            "checklist": json.loads(row["checklist_json"]),
            "matched_schemes": json.loads(row["schemes_json"]),
            "selected_kiosk": json.loads(row["kiosk_json"]) if row["kiosk_json"] else None,
            "updated_at": row["updated_at"],
            "expires_at": row["expires_at"],
        }

    def delete_caller_data(self, phone_hash: str) -> int:
        """DPDP Act 2023 Right to Erasure ('mera data delete karo')."""
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM consented_records WHERE phone_hash = ?",
                (phone_hash,),
            )
            conn.commit()
            return cur.rowcount

    def purge_expired(self) -> int:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM consented_records WHERE expires_at <= ?",
                (now_iso,),
            )
            conn.commit()
            return cur.rowcount
