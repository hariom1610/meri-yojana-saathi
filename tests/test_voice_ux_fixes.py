"""Tests for the 4 live voice-UX fixes: layout, TTS sanitization, PAPERS acks + English yes/no, auto-listen."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi.routing import APIRoute

from backend.config import Settings
from backend.engine.dialogue import to_devanagari_tts
from backend.engine.nlu import parse_utterance
from backend.main import create_app
from backend.models import CallerSlots, CallStage, StartCallRequest, TurnRequest
from tests.conftest import make_test_orchestrator


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_voice_first_layout_defaults_and_collapsed_telemetry():
    html = (REPO_ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    css = (REPO_ROOT / "frontend" / "css" / "styles.css").read_text(encoding="utf-8")

    # Voice TTS toggle defaults to ON
    assert 'id="btn-tts-toggle"' in html and ">Voice: ON</button>" in html
    # Text input & Send are outside the collapsed Edge-Case drawer
    edge_idx = html.index('<details class="edge-box">')
    assert html.index('id="utterance-input"') < edge_idx
    assert html.index('id="btn-send"') < edge_idx
    # Mic live status container present
    assert 'id="mic-status"' in html
    # Telemetry panel is collapsed by default
    assert '<details class="panel telemetry-details">' in html
    assert '<details class="panel telemetry-details" open>' not in html
    # Transcript height & message font size enlarged
    assert "min-height: 320px;" in css
    assert "font-size: 15px;" in css


def test_speech_js_and_app_js_sanitization_and_handsfree_loop():
    speech_js = (REPO_ROOT / "frontend" / "js" / "speech.js").read_text(encoding="utf-8")
    app_js = (REPO_ROOT / "frontend" / "js" / "app.js").read_text(encoding="utf-8")

    assert "sanitizeForSpeech" in speech_js
    assert "toDevanagariTTS" in speech_js
    assert "pickVoice" in speech_js
    assert "voiceschanged" in speech_js
    assert "utter.rate = slow ? 0.78 : 0.93;" in speech_js
    assert "utter.pitch = 1.0;" in speech_js
    assert "this.stopListening();" in speech_js
    assert "utter.onend = finish;" in speech_js
    assert "utter.onerror = finish;" in speech_js
    assert "Didn't catch that — tap mic or type below" in speech_js
    assert "interimResults = true" in speech_js
    assert "not-allowed" in speech_js
    assert "unsupported" in speech_js

    assert "isCallActive" in app_js
    assert "350" in app_js
    assert "startListening" in app_js
    assert "Sun raha hoon... / Listening:" in app_js


def test_to_devanagari_tts_and_api_tts_text_field():
    spoken = to_devanagari_tts(
        "Kagaz 2/5: Kya aapke paas Jan Aadhaar Card hai? Check https://ssp.rajasthan.gov.in/ (DBT). Haan ya nahi boliye.",
        lang="hi",
    )
    assert "Kagaz" not in spoken and "https://" not in spoken and "DBT" not in spoken
    assert "क्या आपके पास" in spoken
    assert "जन आधार कार्ड" in spoken
    assert "हाँ या नहीं बोलिए" in spoken

    digits_spoken = to_devanagari_tts("181 ya 112 par call karein", lang="hi")
    assert "१८१" in digits_spoken and "११२" in digits_spoken

    tmp_dir = Path(tempfile.mkdtemp(prefix="yojana_tts_api_"))
    cfg = Settings(
        app_env="test",
        app_port=3000,
        data_dir=REPO_ROOT / "data",
        frontend_dir=REPO_ROOT / "frontend",
        db_path=tmp_dir / "consent.db",
        phone_hash_salt="salt-tts",
        session_ttl_minutes=30,
        consent_retention_days=90,
        max_calls_per_day=100,
        max_call_seconds=360,
        max_token_budget=4000,
        stale_rule_days=90,
        anthropic_api_key="",
        sarvam_api_key="",
        bhashini_api_key="",
        exotel_api_key="",
    )
    app = create_app(cfg)
    routes = {r.path: r for r in app.routes if isinstance(r, APIRoute)}

    started = routes["/api/call/start"].endpoint(StartCallRequest(phone_number="9829899991"))
    assert "tts_text" in started and "नमस्ते" in started["tts_text"]
    sid = started["session"]["session_id"]

    turn_res = routes["/api/call/turn"].endpoint(TurnRequest(session_id=sid, text="Hindi"))
    assert "tts_text" in turn_res and "हां" not in turn_res["tts_text"] or "हाँ" in turn_res["tts_text"]

    resumed = routes["/api/call/resume"].endpoint(StartCallRequest(phone_number="9829899992"))
    assert "tts_text" in resumed and "नमस्ते" in resumed["tts_text"]


def test_english_yes_no_variants_in_nlu():
    for yes_phrase in ("yes", "yeah", "yup", "ok"):
        res = parse_utterance(yes_phrase, CallerSlots())
        assert res.is_yes is True and res.is_no is False, f"Failed for {yes_phrase}"

    for no_phrase in ("no", "nope", "not yet"):
        res = parse_utterance(no_phrase, CallerSlots())
        assert res.is_no is True and res.is_yes is False, f"Failed for {no_phrase}"


def test_papers_stage_acknowledges_each_doc_and_summarizes_ready_missing_and_where_to_get():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829811111")
    assert sess is not None
    for utt in [
        "Hindi",
        "Haan",
        "Mere pati guzar gaye hain, main 62 saal ki hoon, Kota Ladpura se hoon, koi kamai nahi, bank khata hai, koi pension nahi",
        "Haan",
    ]:
        sess = orch.handle_turn(sess.session_id, utt)
    assert sess.stage == CallStage.PAPERS
    assert len(sess.checklist) >= 4

    # First doc -> answer English "yes" while in Hindi session
    first_doc = sess.checklist[0]
    sess = orch.handle_turn(sess.session_id, "yes")
    assert f"Badhiya, {first_doc.name_hi} note kar liya." in sess.last_bot_reply

    # Second doc -> answer "not yet"
    second_doc = sess.checklist[1]
    sess = orch.handle_turn(sess.session_id, "not yet")
    assert (
        f"Theek hai, {second_doc.name_hi} nahi hai—ise banwane ka tareeka baad mein bataunga."
        in sess.last_bot_reply
    )

    # Answer remaining docs -> final summary must mention ready, missing, and where_to_get
    while sess.stage == CallStage.PAPERS:
        sess = orch.handle_turn(sess.session_id, "yup")

    assert sess.stage == CallStage.APPLY
    assert "Taiyaar kagaz:" in sess.last_bot_reply
    assert first_doc.name_hi in sess.last_bot_reply
    assert "Yeh kagaz banwane honge:" in sess.last_bot_reply
    assert second_doc.name_hi in sess.last_bot_reply
    assert second_doc.where_to_get_hi in sess.last_bot_reply
