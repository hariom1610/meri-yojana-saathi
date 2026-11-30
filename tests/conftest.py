"""Shared test helpers and isolated orchestrator factory (works with pytest or unittest)."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from backend.config import Settings
from backend.security.rate_limit import CallRateLimiter
from backend.storage.session_store import SessionStore
from backend.storage.consent_store import ConsentStore
from backend.adapters.llm_adapter import LLMAdapter
from backend.adapters.speech_adapter import SpeechAdapterRegistry
from backend.adapters.telephony_adapter import TelephonyAdapter
from backend.engine.rule_loader import KnowledgeBase
from backend.engine.dialogue import DialogueOrchestrator


def make_test_orchestrator(max_calls_per_day: int = 5, max_token_budget: int = 4000) -> DialogueOrchestrator:
    repo_root = Path(__file__).resolve().parent.parent
    tmp_dir = Path(tempfile.mkdtemp(prefix="yojana_test_"))
    cfg = Settings(
        app_env="test",
        app_port=3000,
        data_dir=repo_root / "data",
        frontend_dir=repo_root / "frontend",
        db_path=tmp_dir / "consent_test.db",
        phone_hash_salt="test-salt-123",
        session_ttl_minutes=30,
        consent_retention_days=90,
        max_calls_per_day=max_calls_per_day,
        max_call_seconds=360,
        max_token_budget=max_token_budget,
        stale_rule_days=90,
        anthropic_api_key="",
        sarvam_api_key="",
        bhashini_api_key="",
        exotel_api_key="",
    )
    kb = KnowledgeBase(cfg.data_dir, stale_rule_days=cfg.stale_rule_days)
    return DialogueOrchestrator(
        settings=cfg,
        kb=kb,
        sessions=SessionStore(ttl_minutes=cfg.session_ttl_minutes),
        consent_store=ConsentStore(cfg.db_path, retention_days=cfg.consent_retention_days),
        rate_limiter=CallRateLimiter(max_calls_per_day=cfg.max_calls_per_day),
        llm=LLMAdapter(api_key=""),
        speech=SpeechAdapterRegistry(sarvam_key="", bhashini_key=""),
        telephony=TelephonyAdapter(exotel_key=""),
    )
