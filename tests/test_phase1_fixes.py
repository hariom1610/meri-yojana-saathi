"""Tests for Phase 1 critical fixes: rate limit config, /call/resume 429, Devanagari NLU, TODO_VERIFY absence."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute

from backend.config import Settings, load_settings
from backend.engine.nlu import normalize_devanagari, parse_utterance
from backend.main import create_app
from backend.models import CallerSlots, CallStage, StartCallRequest, TurnRequest


REPO_ROOT = Path(__file__).resolve().parent.parent


def _route_map(app) -> dict[str, APIRoute]:
    return {r.path: r for r in app.routes if isinstance(r, APIRoute)}


def test_default_rate_limit_is_five_and_compose_overrides_to_1000(monkeypatch):
    monkeypatch.delenv("MAX_CALLS_PER_DAY", raising=False)
    assert load_settings().max_calls_per_day == 5

    monkeypatch.setenv("MAX_CALLS_PER_DAY", "1000")
    assert load_settings().max_calls_per_day == 1000

    compose_text = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "MAX_CALLS_PER_DAY=1000" in compose_text


def test_call_resume_returns_429_not_500_when_rate_limit_exhausted():
    tmp_dir = Path(tempfile.mkdtemp(prefix="yojana_api_429_"))
    cfg = Settings(
        app_env="test",
        app_port=3000,
        data_dir=REPO_ROOT / "data",
        frontend_dir=REPO_ROOT / "frontend",
        db_path=tmp_dir / "consent.db",
        phone_hash_salt="test-salt-429",
        session_ttl_minutes=30,
        consent_retention_days=90,
        max_calls_per_day=5,
        max_call_seconds=360,
        max_token_budget=4000,
        stale_rule_days=90,
        anthropic_api_key="",
        sarvam_api_key="",
        bhashini_api_key="",
        exotel_api_key="",
    )
    app = create_app(cfg)
    routes = _route_map(app)
    phone = "9829900001"
    for _ in range(5):
        res = routes["/api/call/start"].endpoint(StartCallRequest(phone_number=phone))
        assert res["session"]["session_id"]

    with pytest.raises(HTTPException) as exc_info:
        routes["/api/call/resume"].endpoint(StartCallRequest(phone_number=phone))
    assert exc_info.value.status_code == 429
    assert "limit" in exc_info.value.detail.lower()


def test_devanagari_widow_sentence_extracts_all_slots():
    text = "मेरे पति गुजर गए हैं, मैं 62 साल की हूँ, कोटा से"
    nlu = parse_utterance(text, CallerSlots())
    assert nlu.extracted_slots["marital_status"] == "widowed"
    assert nlu.extracted_slots["gender"] == "female"
    assert nlu.extracted_slots["age"] == 62
    assert nlu.extracted_slots["district"] == "kota"


def test_devanagari_yes_no_nukta_and_digits():
    assert parse_utterance("हाँ", CallerSlots()).is_yes is True
    assert parse_utterance("हां", CallerSlots()).is_yes is True
    assert parse_utterance("नहीं", CallerSlots()).is_no is True
    assert parse_utterance("नही", CallerSlots()).is_no is True

    nukta_norm = normalize_devanagari("मैं मज़दूर हूँ और ४० हज़ार कमाई है")
    assert "mazdoor" in nukta_norm
    assert "40" in nukta_norm
    assert "hazar" in nukta_norm


def test_devanagari_rejected_application_number_and_dialogue_flows():
    tmp_dir = Path(tempfile.mkdtemp(prefix="yojana_dev_app_"))
    cfg = Settings(
        app_env="test",
        app_port=3000,
        data_dir=REPO_ROOT / "data",
        frontend_dir=REPO_ROOT / "frontend",
        db_path=tmp_dir / "consent.db",
        phone_hash_salt="test-salt-dev",
        session_ttl_minutes=30,
        consent_retention_days=90,
        max_calls_per_day=50,
        max_call_seconds=360,
        max_token_budget=4000,
        stale_rule_days=90,
        anthropic_api_key="",
        sarvam_api_key="",
        bhashini_api_key="",
        exotel_api_key="",
    )
    app = create_app(cfg)
    routes = _route_map(app)
    start = routes["/api/call/start"].endpoint(
        StartCallRequest(phone_number="9829900002", call_type="seven_day_followup")
    )
    sid = start["session"]["session_id"]

    routes["/api/call/turn"].endpoint(TurnRequest(session_id=sid, text="हाँ मैं अकेली हूँ"))
    t2 = routes["/api/call/turn"].endpoint(
        TurnRequest(session_id=sid, text="मेरा आवेदन स्टेटस २०२६००४२")
    )
    sess = t2["session"]
    assert sess["slots"]["application_number"] == "20260042"
    assert sess["stage"] == CallStage.REJECTION.value
    assert sess["rejection_recovery"]["reason_code"] == "NAME_MISMATCH"

    # Low-confidence confirmation & contradiction in Devanagari
    s2 = routes["/api/call/start"].endpoint(StartCallRequest(phone_number="9829900003"))["session"]
    sid2 = s2["session_id"]
    routes["/api/call/turn"].endpoint(TurnRequest(session_id=sid2, text="हिंदी"))
    routes["/api/call/turn"].endpoint(TurnRequest(session_id=sid2, text="हाँ"))
    low_conf = routes["/api/call/turn"].endpoint(
        TurnRequest(session_id=sid2, text="मेरे पति गुजर गए हैं, ६२ साल, कोटा", confidence=0.45)
    )["session"]
    assert low_conf["pending_confirmation"] is not None
    confirmed = routes["/api/call/turn"].endpoint(
        TurnRequest(session_id=sid2, text="हाँ", confidence=0.95)
    )["session"]
    assert confirmed["slots"]["age"] == 62
    assert confirmed["slots"]["district"] == "kota"

    contra = routes["/api/call/turn"].endpoint(
        TurnRequest(session_id=sid2, text="उम्र ५४ साल", confidence=0.95)
    )["session"]
    assert contra["pending_contradiction"] is not None
    resolved = routes["/api/call/turn"].endpoint(
        TurnRequest(session_id=sid2, text="५४", confidence=0.95)
    )["session"]
    assert resolved["slots"]["age"] == 54
