"""10 End-to-End Persona Tests covering rural Rajasthan & migrant worker journeys."""

from __future__ import annotations

from backend.models import CallStage
from tests.conftest import make_test_orchestrator


def test_persona_01_kota_widow_full_end_to_end():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800001")
    assert sess is not None
    for utt in [
        "Hindi",
        "Haan theek hai",
        "Mere pati guzar gaye hain, main 62 saal ki hoon, ghar chalane ko paisa nahi hai",
        "Kota Ladpura se hoon",
        "Nahi koi pension nahi milti",
        "Haan bank khata hai",
        "Haan kagazat check kariye",
        "Haan Aadhaar hai",
        "Haan Jan Aadhaar hai",
        "Nahi pati ka mrityu praman patra nahi hai",
        "Haan bank passbook hai",
        "Haan voter ID hai",
        "9829809999",
    ]:
        sess = orch.handle_turn(sess.session_id, utt)

    scheme_ids = [s.scheme_id for s in sess.matched_schemes]
    assert "rj_vidhwa_pension" in scheme_ids
    assert any(d.key == "death_certificate" and d.status == "missing" for d in sess.checklist)
    assert sess.selected_kiosk is not None and sess.selected_kiosk["block"] == "ladpura"
    assert len(sess.sms_log) == 1 and "IMPORTANT" in sess.sms_log[0].body
    assert len(sess.callbacks) == 1


def test_persona_02_hadoti_marwari_widow_dialect_switch():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800002")
    assert sess is not None
    sess = orch.handle_turn(sess.session_id, "Marwari mein bolo")
    assert sess.language == "hadoti"
    sess = orch.handle_turn(sess.session_id, "Haan")
    sess = orch.handle_turn(
        sess.session_id,
        "Mhare pati guzar gya, 60 baras, Sangod Kota, paisa koni, bank khata hai, koi pension nahi",
    )
    assert any(s.scheme_id == "rj_vidhwa_pension" for s in sess.matched_schemes)


def test_persona_03_marginal_farmer_pm_kisan_and_nfsa():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800003")
    assert sess is not None
    for utt in [
        "Hindi",
        "Haan",
        "Main kisan hoon, mere paas 4 bigha zameen hai, Kota Kaithoon se hoon",
        "Salana aay 40 hazar hai",
        "Haan bank khata hai",
    ]:
        sess = orch.handle_turn(sess.session_id, utt)
    ids = {s.scheme_id for s in sess.matched_schemes}
    assert "central_pm_kisan" in ids
    assert "central_nfsa_ration" in ids


def test_persona_04_jaipur_senior_citizen_old_age_pension():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800004")
    assert sess is not None
    for utt in [
        "Hindi",
        "Haan",
        "Mere pita 68 saal ke hain, shadishuda hain, Sanganer Jaipur se, salana aay 36 hazar hai, bank khata hai, koi pension nahi",
    ]:
        sess = orch.handle_turn(sess.session_id, utt)
    assert any(s.scheme_id == "rj_vriddhavastha_pension" for s in sess.matched_schemes)


def test_persona_05_divyang_disability_pension():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800005")
    assert sess is not None
    for utt in [
        "Hindi",
        "Haan",
        "Main divyang hoon, Jaipur Bassi se, salana aay 30 hazar hai, koi pension nahi, bank khata hai",
    ]:
        sess = orch.handle_turn(sess.session_id, utt)
    assert any(s.scheme_id == "rj_vishesh_yogyajan_pension" for s in sess.matched_schemes)


def test_persona_06_widow_with_children_matches_palanhar_and_vidhwa():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800006")
    assert sess is not None
    for utt in [
        "Hindi",
        "Haan",
        "Mere pati guzar gaye hain, mere 2 bacche school jaate hain, main 34 saal ki hoon, Kota se, salana aay 30 hazar, bank khata hai, koi pension nahi",
    ]:
        sess = orch.handle_turn(sess.session_id, utt)
    ids = {s.scheme_id for s in sess.matched_schemes}
    assert "rj_vidhwa_pension" in ids
    assert "rj_palanhar" in ids


def test_persona_07_rejected_application_name_mismatch_recovery():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800007", call_type="seven_day_followup")
    assert sess is not None
    sess = orch.handle_turn(sess.session_id, "Haan main khud aavedak hoon aur akele hoon")
    sess = orch.handle_turn(sess.session_id, "20260042")
    assert sess.stage == CallStage.REJECTION
    assert sess.rejection_recovery is not None
    assert sess.rejection_recovery["reason_code"] == "NAME_MISMATCH"
    assert "CPGRAMS" in sess.rejection_recovery["grievance_route"]
    assert len(sess.sms_log) == 1


def test_persona_08_delayed_pm_kisan_dbt_recovery():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800008")
    assert sess is not None
    orch.handle_turn(sess.session_id, "English")
    orch.handle_turn(sess.session_id, "Yes")
    orch.handle_turn(sess.session_id, "Check my application status")
    orch.handle_turn(sess.session_id, "Yes I am alone")
    sess = orch.handle_turn(sess.session_id, "20260108")
    assert sess.rejection_recovery is not None
    assert sess.rejection_recovery["reason_code"] == "DBT_NOT_SEEDED"


def test_persona_09_keypad_only_dtmf_user():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800009")
    assert sess is not None
    sess = orch.handle_dtmf(sess.session_id, "2")
    assert sess.language == "en"
    sess = orch.handle_dtmf(sess.session_id, "3")
    assert sess.stage == CallStage.FOLLOW_UP
    assert sess.pending_privacy_check is True


def test_persona_10_tamil_migrant_worker():
    orch = make_test_orchestrator()
    sess, _ = orch.start_call("9829800010")
    assert sess is not None
    sess = orch.handle_turn(sess.session_id, "Tamil")
    assert sess.language == "ta"
    sess = orch.handle_turn(sess.session_id, "Aam")
    sess = orch.handle_turn(
        sess.session_id,
        "En kanavar iranthuvittar, age 58, Jaipur, no income, bank account hai, no pension",
    )
    assert any(s.scheme_id == "rj_vidhwa_pension" for s in sess.matched_schemes)
