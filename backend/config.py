"""Zero-key-safe runtime configuration for Meri Yojana Saathi."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


def _env_key(name: str) -> str:
    val = os.getenv(name, "").strip()
    if val.lower().startswith("your_") or val in {"", "changeme", "placeholder"}:
        return ""
    return val


@dataclass(frozen=True)
class Settings:
    app_env: str
    app_port: int
    data_dir: Path
    frontend_dir: Path
    db_path: Path
    phone_hash_salt: str
    session_ttl_minutes: int
    consent_retention_days: int
    max_calls_per_day: int
    max_call_seconds: int
    max_token_budget: int
    stale_rule_days: int
    # Optional external API keys (never required to boot)
    anthropic_api_key: str
    sarvam_api_key: str
    bhashini_api_key: str
    exotel_api_key: str

    @property
    def integrations_status(self) -> dict[str, dict[str, str | bool]]:
        not_wired = "key detected - live integration not wired in this prototype (planned for finale)"
        return {
            "claude_llm": {
                "configured": bool(self.anthropic_api_key),
                "mode": not_wired if self.anthropic_api_key else "local_deterministic_fallback",
                "message": (
                    f"ANTHROPIC_API_KEY {not_wired}"
                    if self.anthropic_api_key
                    else "ANTHROPIC_API_KEY key not set — running local deterministic NLU & phrasing"
                ),
            },
            "sarvam_speech": {
                "configured": bool(self.sarvam_api_key),
                "mode": not_wired if self.sarvam_api_key else "browser_web_speech_fallback",
                "message": (
                    f"SARVAM_API_KEY {not_wired}"
                    if self.sarvam_api_key
                    else "SARVAM_API_KEY key not set — using Browser Web Speech API + text/keypad"
                ),
            },
            "bhashini_speech": {
                "configured": bool(self.bhashini_api_key),
                "mode": not_wired if self.bhashini_api_key else "browser_web_speech_fallback",
                "message": (
                    f"BHASHINI_API_KEY {not_wired}"
                    if self.bhashini_api_key
                    else "BHASHINI_API_KEY key not set — using Browser Web Speech API + dialect normalizer"
                ),
            },
            "exotel_telephony": {
                "configured": bool(self.exotel_api_key),
                "mode": not_wired if self.exotel_api_key else "local_simulator_mock",
                "message": (
                    f"EXOTEL_API_KEY {not_wired}"
                    if self.exotel_api_key
                    else "EXOTEL_API_KEY key not set — using Browser Phone Simulator & local SMS inbox"
                ),
            },
        }


def load_settings() -> Settings:
    repo_root = Path(__file__).resolve().parent.parent
    return Settings(
        app_env=os.getenv("APP_ENV", "prototype"),
        app_port=int(os.getenv("APP_PORT", "3000")),
        data_dir=Path(os.getenv("DATA_DIR", str(repo_root / "data"))),
        frontend_dir=Path(os.getenv("FRONTEND_DIR", str(repo_root / "frontend"))),
        db_path=Path(os.getenv("DB_PATH", str(Path(tempfile.gettempdir()) / "yojana_consent.db"))),
        phone_hash_salt=os.getenv("PHONE_HASH_SALT", "yojana-saathi-prototype-salt-v1"),
        session_ttl_minutes=int(os.getenv("SESSION_TTL_MINUTES", "30")),
        consent_retention_days=int(os.getenv("CONSENT_RETENTION_DAYS", "90")),
        max_calls_per_day=int(os.getenv("MAX_CALLS_PER_DAY", "5")),
        max_call_seconds=int(os.getenv("MAX_CALL_SECONDS", "360")),
        max_token_budget=int(os.getenv("MAX_TOKEN_BUDGET", "4000")),
        stale_rule_days=int(os.getenv("STALE_RULE_DAYS", "90")),
        anthropic_api_key=_env_key("ANTHROPIC_API_KEY"),
        sarvam_api_key=_env_key("SARVAM_API_KEY"),
        bhashini_api_key=_env_key("BHASHINI_API_KEY"),
        exotel_api_key=_env_key("EXOTEL_API_KEY"),
    )
