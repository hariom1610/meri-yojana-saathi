"""CI Gate: strictly validates all YAML schemes, source URLs, freshness dates, and i18n packs."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from backend.engine.rule_loader import KnowledgeBase, RuleValidationError, is_rule_stale, validate_scheme_dict


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_all_six_schemes_load_and_have_valid_source_urls():
    kb = KnowledgeBase(REPO_ROOT / "data")
    assert len(kb.schemes) == 6, f"Expected 6 seeded schemes, found {len(kb.schemes)}"
    ids = {s["id"] for s in kb.schemes}
    assert ids == {
        "rj_vidhwa_pension",
        "rj_vriddhavastha_pension",
        "rj_vishesh_yogyajan_pension",
        "rj_palanhar",
        "central_pm_kisan",
        "central_nfsa_ration",
    }
    for s in kb.schemes:
        assert s["source_url"].startswith("https://")
        assert "TODO_VERIFY" not in s["benefit_summary_en"]
        assert "TODO_VERIFY" not in s["benefit_summary_hi"]
        assert len(s["required_documents"]) >= 3


def test_ci_fails_on_missing_source_url():
    bad_scheme = {
        "id": "broken_scheme",
        "name_en": "Broken",
        "name_hi": "Broken",
        "level": "state",
        "source_url": "",
        "last_verified": "2026-10-01",
        "eligibility_rules": {"all": []},
        "required_documents": [{"key": "aadhaar"}],
    }
    try:
        validate_scheme_dict(bad_scheme, "broken.yaml")
        raise AssertionError("Expected RuleValidationError for missing source_url")
    except RuleValidationError as exc:
        assert "source_url" in str(exc)


def test_stale_rule_detection_over_90_days():
    kb = KnowledgeBase(REPO_ROOT / "data")
    scheme = kb.get_scheme_by_id("rj_vidhwa_pension")
    assert scheme is not None
    assert not is_rule_stale(scheme, max_age_days=90, today=date(2026, 11, 29))
    assert is_rule_stale(scheme, max_age_days=90, today=date(2027, 4, 1))


def test_all_five_language_packs_have_core_keys():
    kb = KnowledgeBase(REPO_ROOT / "data")
    assert set(kb.i18n.keys()) == {"hi", "hadoti", "en", "mr", "ta"}
    required_keys = ["greeting", "consent_ask", "scam_warning", "distress_help", "dtmf_fallback", "deleted_ok"]
    for lang, pack in kb.i18n.items():
        for k in required_keys:
            assert k in pack and pack[k].strip(), f"Missing key {k} in {lang}.yaml"
