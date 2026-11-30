"""Tests for Phase 2 important fixes: status false-positive, schemes aloud, PrivateAttr SMS, honest adapters, gender-neutral prompts."""

from __future__ import annotations

import json
import sqlite3
import tempfile
from pathlib import Path

from backend.adapters.llm_adapter import LLMAdapter
from backend.adapters.speech_adapter import SpeechAdapterRegistry
from backend.adapters.telephony_adapter import TelephonyAdapter
from backend.config import Settings
from backend.engine.nlu import parse_utterance
from backend.engine.rule_loader import KnowledgeBase
from backend.models import CallerSlots, CallStage
from tests.conftest import make_test_orchestrator


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_status_false_positive_application_intent_does_not_trigger_followup():
    nlu = parse_utterance("Mujhe vidhwa pension ke liye application karna hai", CallerSlots())
    assert nlu.is_status_intent is False

    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829600001")
    assert sess is not None
    orch.handle_turn(sess.session_id, "Hindi")
    orch.handle_turn(sess.session_id, "Haan")
    sess = orch.handle_turn(sess.session_id, "Mujhe vidhwa pension ke liye application karna hai")
    assert sess.stage != CallStage.FOLLOW_UP
    assert sess.pending_privacy_check is False

    # Explicit status intents still work
    for phrase in ["check status", "aavedan ka status batao", "mera paisa nahi aaya", "namanzoor ho gaya"]:
        assert parse_utterance(phrase, CallerSlots()).is_status_intent is True


def test_matched_schemes_named_aloud_without_plus_n_placeholder():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829600002")
    assert sess is not None
    orch.handle_turn(sess.session_id, "Hindi")
    orch.handle_turn(sess.session_id, "Haan")
    sess = orch.handle_turn(
        sess.session_id,
        "Main kisan hoon, mere paas 4 bigha zameen hai, Kota Kaithoon se hoon, salana aay 40 hazar hai, bank khata hai",
    )
    assert len(sess.matched_schemes) >= 2
    assert "aur yojana" not in sess.last_bot_reply
    for match in sess.matched_schemes[:3]:
        assert match.name_hi in sess.last_bot_reply

    # English flow names schemes in English
    orch2 = make_test_orchestrator()
    s2, _ = orch2.start_call("9829600003")
    assert s2 is not None
    orch2.handle_turn(s2.session_id, "English")
    orch2.handle_turn(s2.session_id, "Yes")
    s2 = orch2.handle_turn(
        s2.session_id,
        "I am a farmer with 4 bigha land in Kota, income 40 thousand, I have a bank account",
    )
    assert len(s2.matched_schemes) >= 2
    for match in s2.matched_schemes[:3]:
        assert match.name_en in s2.last_bot_reply


def test_raw_phone_never_serialized_or_persisted_and_rejection_sms_uses_it_or_skips_when_empty():
    orch = make_test_orchestrator()
    raw_phone = "9829612345"
    # Give consent first so SQLite consent DB actually persists a record for this phone
    init_sess, _ = orch.start_call(raw_phone)
    assert init_sess is not None
    orch.handle_turn(init_sess.session_id, "Hindi")
    orch.handle_turn(init_sess.session_id, "Haan")

    sess, _ = orch.start_call(raw_phone, call_type="seven_day_followup")
    assert sess is not None
    assert sess._raw_phone == raw_phone

    # Raw phone must never appear in model_dump or JSON
    dumped = json.dumps(sess.model_dump())
    assert raw_phone not in dumped
    assert "9829000000" not in dumped

    orch.handle_turn(sess.session_id, "Haan main khud aavedak hoon aur akele hoon")
    sess = orch.handle_turn(sess.session_id, "20260042")
    assert sess.rejection_recovery is not None
    assert len(sess.sms_log) == 1
    assert sess.sms_log[0].to_masked == "XXXXXX2345"

    # Also verify SQLite consent DB never stores raw phone number
    dumped_after = json.dumps(sess.model_dump())
    assert raw_phone not in dumped_after
    with sqlite3.connect(str(orch.settings.db_path)) as conn:
        rows = conn.execute("SELECT * FROM consented_records").fetchall()
    assert rows
    for row in rows:
        assert raw_phone not in str(row)

    # Resumed session has empty _raw_phone -> skips SMS but still shows fix plan
    orch2 = make_test_orchestrator()
    phone2 = "9829654321"
    s2, _ = orch2.start_call(phone2)
    assert s2 is not None
    orch2.handle_turn(s2.session_id, "Hindi")
    orch2.handle_turn(s2.session_id, "Haan")
    orch2.drop_call(s2.session_id)

    resumed, was_resumed = orch2.resume_dropped_call(phone2)
    assert was_resumed is True
    assert resumed._raw_phone == ""
    orch2.handle_turn(resumed.session_id, "status")
    orch2.handle_turn(resumed.session_id, "Haan main akele hoon")
    resumed = orch2.handle_turn(resumed.session_id, "20260042")
    assert resumed.rejection_recovery is not None
    assert resumed.rejection_recovery["reason_code"] == "NAME_MISMATCH"
    assert len(resumed.sms_log) == 0


def test_honest_adapter_labels_when_keys_present():
    expected = "key detected - live integration not wired in this prototype (planned for finale)"
    llm_res = LLMAdapter(api_key="dummy-key").test_connection()
    assert llm_res.mode == expected
    assert expected in llm_res.message

    speech = SpeechAdapterRegistry(sarvam_key="dummy-s", bhashini_key="dummy-b")
    assert speech.test_provider("sarvam_speech").mode == expected
    assert speech.test_provider("bhashini_speech").mode == expected

    tel_res = TelephonyAdapter(exotel_key="dummy-e").test_connection()
    assert tel_res["mode"] == expected
    assert expected in str(tel_res["message"])

    tmp_dir = Path(tempfile.mkdtemp(prefix="yojana_cfg_"))
    cfg = Settings(
        app_env="test",
        app_port=3000,
        data_dir=REPO_ROOT / "data",
        frontend_dir=REPO_ROOT / "frontend",
        db_path=tmp_dir / "consent.db",
        phone_hash_salt="salt",
        session_ttl_minutes=30,
        consent_retention_days=90,
        max_calls_per_day=5,
        max_call_seconds=360,
        max_token_budget=4000,
        stale_rule_days=90,
        anthropic_api_key="a",
        sarvam_api_key="s",
        bhashini_api_key="b",
        exotel_api_key="e",
    )
    status = cfg.integrations_status
    for k in ("claude_llm", "sarvam_speech", "bhashini_speech", "exotel_telephony"):
        assert status[k]["configured"] is True
        assert status[k]["mode"] == expected


def test_gender_neutral_hindi_and_hadoti_prompts():
    kb = KnowledgeBase(REPO_ROOT / "data")
    hi_text = " ".join(str(v) for v in kb.i18n["hi"].values())
    hadoti_text = " ".join(str(v) for v in kb.i18n["hadoti"].values())
    for feminine_only in ("karengi", "chahti hain", "rehti hain", "sakti hain"):
        assert feminine_only not in hi_text
        assert feminine_only not in hadoti_text
