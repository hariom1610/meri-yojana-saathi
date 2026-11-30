"""Tests for the 4 live voice-UX fixes: layout, TTS sanitization, PAPERS acks + English yes/no, auto-listen."""

from __future__ import annotations

from pathlib import Path

from backend.engine.nlu import parse_utterance
from backend.models import CallerSlots, CallStage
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
    assert "Kaagaz" in speech_js
    assert "utter.onend" in speech_js
    assert "interimResults = true" in speech_js
    assert "not-allowed" in speech_js
    assert "unsupported" in speech_js

    assert "400" in app_js
    assert "startListening" in app_js
    assert "Sun raha hoon... / Listening:" in app_js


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
