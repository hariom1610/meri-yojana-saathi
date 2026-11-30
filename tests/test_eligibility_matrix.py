"""120 deterministic eligibility tests (20 test cases for each of the 6 seeded schemes)."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from backend.models import CallerSlots
from backend.engine.rule_loader import KnowledgeBase
from backend.engine.eligibility import evaluate_schemes

KB = KnowledgeBase(Path(__file__).resolve().parent.parent / "data")


def _matches(scheme_id: str, **slot_kwargs) -> bool:
    slots = CallerSlots(**slot_kwargs)
    matched = evaluate_schemes(slots, KB.schemes, language="hi", today=date(2026, 11, 29))
    return any(m.scheme_id == scheme_id for m in matched)


# 20 cases for rj_vidhwa_pension
VIDHWA_CASES = [
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 62, "annual_income": 24000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 18, "annual_income": 48000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "divorced", "age": 35, "annual_income": 30000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "abandoned", "age": 42, "annual_income": 0, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 75, "annual_income": 12000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 25, "annual_income": 47999, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "divorced", "age": 55, "annual_income": 40000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "abandoned", "age": 19, "annual_income": 20000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 17, "annual_income": 24000, "existing_pension": False}, False),  # underage
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 62, "annual_income": 48001, "existing_pension": False}, False),  # income over cap
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 62, "annual_income": 24000, "existing_pension": True}, False),   # already gets pension
    ({"state": "rajasthan", "gender": "male", "marital_status": "widowed", "age": 62, "annual_income": 24000, "existing_pension": False}, False),    # wrong gender
    ({"state": "rajasthan", "gender": "female", "marital_status": "married", "age": 45, "annual_income": 24000, "existing_pension": False}, False),  # married
    ({"state": "rajasthan", "gender": "female", "marital_status": "single", "age": 30, "annual_income": 24000, "existing_pension": False}, False),   # single
    ({"state": "gujarat", "gender": "female", "marital_status": "widowed", "age": 62, "annual_income": 24000, "existing_pension": False}, False),    # wrong state
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": None, "annual_income": 24000, "existing_pension": False}, False),# missing age
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 62, "annual_income": None, "existing_pension": False}, False),   # missing income
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 62, "annual_income": 24000, "existing_pension": None}, False),   # missing pension flag
    ({"state": "rajasthan", "gender": None, "marital_status": "widowed", "age": 62, "annual_income": 24000, "existing_pension": False}, False),      # missing gender
    ({"state": "rajasthan", "gender": "female", "marital_status": "widowed", "age": 50, "annual_income": 120000, "existing_pension": False}, False), # high income
]

# 20 cases for rj_vriddhavastha_pension
OLD_AGE_CASES = [
    ({"state": "rajasthan", "gender": "female", "age": 55, "annual_income": 48000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "age": 62, "annual_income": 24000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "male", "age": 58, "annual_income": 48000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "male", "age": 72, "annual_income": 18000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "other", "age": 55, "annual_income": 30000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "age": 80, "annual_income": 0, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "male", "age": 65, "annual_income": 36000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "other", "age": 60, "annual_income": 45000, "existing_pension": False}, True),
    ({"state": "rajasthan", "gender": "female", "age": 54, "annual_income": 24000, "existing_pension": False}, False), # female <55
    ({"state": "rajasthan", "gender": "male", "age": 57, "annual_income": 24000, "existing_pension": False}, False),   # male <58
    ({"state": "rajasthan", "gender": "male", "age": 55, "annual_income": 24000, "existing_pension": False}, False),   # male 55 ineligible
    ({"state": "rajasthan", "gender": "other", "age": 54, "annual_income": 24000, "existing_pension": False}, False),  # other <55
    ({"state": "rajasthan", "gender": "female", "age": 65, "annual_income": 48001, "existing_pension": False}, False), # income >48k
    ({"state": "rajasthan", "gender": "male", "age": 68, "annual_income": 24000, "existing_pension": True}, False),    # existing pension
    ({"state": "maharashtra", "gender": "male", "age": 68, "annual_income": 24000, "existing_pension": False}, False), # wrong state
    ({"state": "rajasthan", "gender": "male", "age": None, "annual_income": 24000, "existing_pension": False}, False), # missing age
    ({"state": "rajasthan", "gender": None, "age": 70, "annual_income": 24000, "existing_pension": False}, False),     # missing gender
    ({"state": "rajasthan", "gender": "female", "age": 60, "annual_income": None, "existing_pension": False}, False),  # missing income
    ({"state": "rajasthan", "gender": "female", "age": 60, "annual_income": 24000, "existing_pension": None}, False),  # missing pension flag
    ({"state": "rajasthan", "gender": "male", "age": 35, "annual_income": 20000, "existing_pension": False}, False),   # young male
]

# 20 cases for rj_vishesh_yogyajan_pension
DISABILITY_CASES = [
    ({"state": "rajasthan", "has_disability": True, "annual_income": 60000, "existing_pension": False}, True),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 0, "existing_pension": False}, True),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 30000, "existing_pension": False, "age": 22}, True),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 59999, "existing_pension": False, "gender": "male"}, True),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 45000, "existing_pension": False, "gender": "female"}, True),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 25000, "existing_pension": False, "age": 65}, True),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 15000, "existing_pension": False, "marital_status": "single"}, True),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 50000, "existing_pension": False, "district": "kota"}, True),
    ({"state": "rajasthan", "has_disability": False, "annual_income": 20000, "existing_pension": False}, False),
    ({"state": "rajasthan", "has_disability": None, "annual_income": 20000, "existing_pension": False}, False),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 60001, "existing_pension": False}, False),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 120000, "existing_pension": False}, False),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 30000, "existing_pension": True}, False),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 30000, "existing_pension": None}, False),
    ({"state": "rajasthan", "has_disability": True, "annual_income": None, "existing_pension": False}, False),
    ({"state": "tamil_nadu", "has_disability": True, "annual_income": 30000, "existing_pension": False}, False),
    ({"state": "madhya_pradesh", "has_disability": True, "annual_income": 10000, "existing_pension": False}, False),
    ({"state": "rajasthan", "has_disability": False, "annual_income": 60000, "existing_pension": True}, False),
    ({"state": "rajasthan", "has_disability": True, "annual_income": 75000, "existing_pension": True}, False),
    ({"state": "delhi", "has_disability": True, "annual_income": 20000, "existing_pension": False}, False),
]

# 20 cases for rj_palanhar
PALANHAR_CASES = [
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 120000, "marital_status": "widowed"}, True),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 40000, "marital_status": "widowed"}, True),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 0, "marital_status": "widowed"}, True),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 80000, "has_disability": True}, True),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 119999, "has_disability": True}, True),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 50000, "marital_status": "widowed", "has_disability": True}, True),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 36000, "marital_status": "widowed", "age": 34}, True),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 60000, "has_disability": True, "marital_status": "married"}, True),
    ({"state": "rajasthan", "has_dependent_children": False, "annual_income": 30000, "marital_status": "widowed"}, False),
    ({"state": "rajasthan", "has_dependent_children": None, "annual_income": 30000, "marital_status": "widowed"}, False),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 120001, "marital_status": "widowed"}, False),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 200000, "has_disability": True}, False),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 40000, "marital_status": "married", "has_disability": False}, False),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 40000, "marital_status": "single", "has_disability": False}, False),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": None, "marital_status": "widowed"}, False),
    ({"state": "uttar_pradesh", "has_dependent_children": True, "annual_income": 40000, "marital_status": "widowed"}, False),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 40000, "marital_status": "divorced", "has_disability": False}, False),
    ({"state": "rajasthan", "has_dependent_children": False, "annual_income": 40000, "has_disability": True}, False),
    ({"state": "rajasthan", "has_dependent_children": True, "annual_income": 150000, "marital_status": "widowed"}, False),
    ({"state": "bihar", "has_dependent_children": True, "annual_income": 20000, "has_disability": True}, False),
]

# 20 cases for central_pm_kisan
PM_KISAN_CASES = [
    ({"occupation": "farmer", "land_hectares": 1.0, "has_bank_account": True, "annual_income": 40000}, True),
    ({"occupation": "farmer", "land_hectares": 0.1, "has_bank_account": True, "annual_income": 250000}, True),
    ({"occupation": "farmer", "land_hectares": 2.5, "has_bank_account": True, "annual_income": 100000, "state": "maharashtra"}, True),
    ({"occupation": "farmer", "land_hectares": 0.5, "has_bank_account": True, "annual_income": 0, "state": "tamil_nadu"}, True),
    ({"occupation": "farmer", "land_hectares": 3.0, "has_bank_account": True, "annual_income": 180000}, True),
    ({"occupation": "farmer", "land_hectares": 1.25, "has_bank_account": True, "annual_income": 75000}, True),
    ({"occupation": "farmer", "land_hectares": 0.25, "has_bank_account": True, "annual_income": 30000}, True),
    ({"occupation": "farmer", "land_hectares": 4.0, "has_bank_account": True, "annual_income": 249999}, True),
    ({"occupation": "farmer", "land_hectares": 0.0, "has_bank_account": True, "annual_income": 40000}, False),       # landless
    ({"occupation": "farmer", "land_hectares": None, "has_bank_account": True, "annual_income": 40000}, False),      # missing land
    ({"occupation": "farmer", "land_hectares": 1.0, "has_bank_account": False, "annual_income": 40000}, False),      # no bank
    ({"occupation": "farmer", "land_hectares": 1.0, "has_bank_account": None, "annual_income": 40000}, False),       # missing bank
    ({"occupation": "farmer", "land_hectares": 1.0, "has_bank_account": True, "annual_income": 250001}, False),      # income >2.5L
    ({"occupation": "farmer", "land_hectares": 1.0, "has_bank_account": True, "annual_income": None}, False),        # missing income
    ({"occupation": "daily_wage", "land_hectares": 1.0, "has_bank_account": True, "annual_income": 40000}, False),   # non-farmer
    ({"occupation": "homemaker", "land_hectares": 1.0, "has_bank_account": True, "annual_income": 40000}, False),    # non-farmer
    ({"occupation": None, "land_hectares": 1.0, "has_bank_account": True, "annual_income": 40000}, False),           # missing occupation
    ({"occupation": "farmer", "land_hectares": -0.5, "has_bank_account": True, "annual_income": 40000}, False),      # invalid land
    ({"occupation": "farmer", "land_hectares": 0.0, "has_bank_account": False, "annual_income": 300000}, False),
    ({"occupation": "other", "land_hectares": 2.0, "has_bank_account": True, "annual_income": 50000}, False),
]

# 20 cases for central_nfsa_ration
NFSA_CASES = [
    ({"annual_income": 24000, "land_hectares": 0.0}, True),
    ({"annual_income": 100000, "land_hectares": 2.0}, True),
    ({"annual_income": 0, "land_hectares": 0.0}, True),
    ({"annual_income": 50000, "land_hectares": 1.0}, True),
    ({"annual_income": 99999, "land_hectares": 1.99}, True),
    ({"annual_income": 36000, "land_hectares": 0.5, "state": "rajasthan"}, True),
    ({"annual_income": 60000, "land_hectares": 1.5, "state": "tamil_nadu"}, True),
    ({"annual_income": 80000, "land_hectares": 0.25, "occupation": "daily_wage"}, True),
    ({"annual_income": 40000, "land_hectares": 2.0, "occupation": "farmer"}, True),
    ({"annual_income": 10000, "land_hectares": 0.0, "marital_status": "widowed"}, True),
    ({"annual_income": 100001, "land_hectares": 0.0}, False),      # income >1L
    ({"annual_income": 50000, "land_hectares": 2.01}, False),      # land >2ha
    ({"annual_income": 150000, "land_hectares": 5.0}, False),      # both over
    ({"annual_income": None, "land_hectares": 0.0}, False),        # missing income
    ({"annual_income": 50000, "land_hectares": None}, False),      # missing land
    ({"annual_income": None, "land_hectares": None}, False),       # both missing
    ({"annual_income": 120000, "land_hectares": 1.0}, False),
    ({"annual_income": 90000, "land_hectares": 3.5}, False),
    ({"annual_income": 250000, "land_hectares": 0.5}, False),
    ({"annual_income": 100000, "land_hectares": 2.5}, False),
]


def test_vidhwa_20_cases():
    assert len(VIDHWA_CASES) == 20
    for idx, (slots, expected) in enumerate(VIDHWA_CASES):
        assert _matches("rj_vidhwa_pension", **slots) is expected, f"Vidhwa case {idx} failed: {slots}"


def test_old_age_20_cases():
    assert len(OLD_AGE_CASES) == 20
    for idx, (slots, expected) in enumerate(OLD_AGE_CASES):
        assert _matches("rj_vriddhavastha_pension", **slots) is expected, f"OldAge case {idx} failed: {slots}"


def test_disability_20_cases():
    assert len(DISABILITY_CASES) == 20
    for idx, (slots, expected) in enumerate(DISABILITY_CASES):
        assert _matches("rj_vishesh_yogyajan_pension", **slots) is expected, f"Disability case {idx} failed: {slots}"


def test_palanhar_20_cases():
    assert len(PALANHAR_CASES) == 20
    for idx, (slots, expected) in enumerate(PALANHAR_CASES):
        assert _matches("rj_palanhar", **slots) is expected, f"Palanhar case {idx} failed: {slots}"


def test_pm_kisan_20_cases():
    assert len(PM_KISAN_CASES) == 20
    for idx, (slots, expected) in enumerate(PM_KISAN_CASES):
        assert _matches("central_pm_kisan", **slots) is expected, f"PM-KISAN case {idx} failed: {slots}"


def test_nfsa_20_cases():
    assert len(NFSA_CASES) == 20
    for idx, (slots, expected) in enumerate(NFSA_CASES):
        assert _matches("central_nfsa_ration", **slots) is expected, f"NFSA case {idx} failed: {slots}"


def test_stale_rule_appends_warning_disclaimer():
    slots = CallerSlots(state="rajasthan", gender="female", marital_status="widowed", age=62, annual_income=24000, existing_pension=False)
    matches = evaluate_schemes(slots, KB.schemes, language="en", today=date(2027, 4, 15))
    assert matches and matches[0].is_stale is True
    assert "90 days" in matches[0].disclaimer
