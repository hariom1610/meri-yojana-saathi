"""Edge-case tests: silence->DTMF->helpline, low confidence, contradictions, repeat, outage, distress, drop/resume."""

from __future__ import annotations

from backend.models import CallStage
from tests.conftest import make_test_orchestrator


def test_silence_escalation_to_dtmf_then_helpline():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829700001")
    assert sess is not None
    # Strike 1: re-ask slower
    sess = orch.handle_turn(sess.session_id, "")
    assert sess.transcript[-1].slow_mode is True
    # Strike 2: keypad menu
    sess = orch.handle_turn(sess.session_id, "[noise]")
    assert sess.stage == CallStage.KEYPAD_FALLBACK
    assert "1" in sess.last_bot_reply
    # Strike 3: human helpline callback
    sess = orch.handle_turn(sess.session_id, "")
    assert sess.ended is True
    assert len(sess.callbacks) == 1


def test_low_speech_confidence_asks_confirmation_and_falls_back_dialect():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829700002", language_hint="hadoti")
    assert sess is not None
    orch.handle_turn(sess.session_id, "Hadoti")
    orch.handle_turn(sess.session_id, "Haan")
    # Low confidence utterance (<0.6)
    sess = orch.handle_turn(sess.session_id, "62 baras Kota", confidence=0.45)
    assert sess.pending_confirmation is not None
    assert "kaha" in sess.last_bot_reply.lower()
    # Caller says no -> falls back from Hadoti dialect to Hindi
    sess = orch.handle_turn(sess.session_id, "Nahi", confidence=0.95)
    assert sess.language == "hi"
    assert sess.pending_confirmation is None


def test_contradiction_on_age_asks_clarification_instead_of_guessing():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829700003")
    assert sess is not None
    orch.handle_turn(sess.session_id, "Hindi")
    orch.handle_turn(sess.session_id, "Haan")
    sess = orch.handle_turn(sess.session_id, "Main 62 saal ki vidhwa hoon")
    assert sess.slots.age == 62
    sess = orch.handle_turn(sess.session_id, "Meri umra 54 saal hai")
    assert sess.pending_contradiction is not None
    assert sess.slots.age == 62  # unchanged until clarified
    sess = orch.handle_turn(sess.session_id, "Haan 54 sahi hai")
    assert sess.slots.age == 54


def test_dobara_bolo_repeats_slower():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829700004")
    assert sess is not None
    first_reply = sess.last_bot_reply
    sess = orch.handle_turn(sess.session_id, "Dobara bolo")
    assert sess.transcript[-1].slow_mode is True
    assert first_reply in sess.last_bot_reply


def test_ai_outage_switches_to_scripted_keypad_never_dead_line():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829700005", simulate_outage=True)
    assert sess is not None
    assert sess.stage == CallStage.KEYPAD_FALLBACK
    sess = orch.handle_dtmf(sess.session_id, "9")
    assert sess.ended is True
    assert len(sess.callbacks) == 1


def test_distress_triggers_181_and_112_first():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829700006")
    assert sess is not None
    orch.handle_turn(sess.session_id, "Hindi")
    orch.handle_turn(sess.session_id, "Haan")
    sess = orch.handle_turn(sess.session_id, "Ghar mein khana nahi hai aur maarpeet ho rahi hai")
    assert sess.distress_triggered is True
    assert "181" in sess.last_bot_reply and "112" in sess.last_bot_reply


def test_dropped_call_resumes_checklist_when_consented():
    orch = make_test_orchestrator()
    phone = "9829700007"
    sess, _ = orch.start_call(phone)
    assert sess is not None
    orch.handle_turn(sess.session_id, "Hindi")
    orch.handle_turn(sess.session_id, "Haan")
    sess = orch.handle_turn(
        sess.session_id,
        "Mere pati guzar gaye hain, 62 saal, Kota, paisa nahi hai, bank khata hai, koi pension nahi",
    )
    assert len(sess.checklist) >= 4
    orch.drop_call(sess.session_id)

    resumed_sess, resumed = orch.resume_dropped_call(phone)
    assert resumed is True
    assert len(resumed_sess.checklist) == len(sess.checklist)
    assert resumed_sess.slots.age == 62


def test_shared_phone_privacy_check_blocks_disclosure_if_not_alone():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829700008", call_type="seven_day_followup")
    assert sess is not None
    assert sess.pending_privacy_check is True
    sess = orch.handle_turn(sess.session_id, "Nahi abhi sab log paas baithe hain")
    assert sess.status_lookup is None
    assert len(sess.callbacks) == 1
