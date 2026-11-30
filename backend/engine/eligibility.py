"""Pure deterministic YAML eligibility engine. AI/LLM NEVER decides eligibility."""

from __future__ import annotations

from datetime import date
from typing import Any
from backend.models import CallerSlots, SchemeMatch
from backend.engine.rule_loader import is_rule_stale


def _eval_condition(cond: dict[str, Any], slot_dict: dict[str, Any]) -> tuple[str, str]:
    """
    Evaluate a single rule condition or nested all/any block.
    Returns status in {'pass', 'fail', 'unknown'} and a human-readable trace.
    """
    if "all" in cond:
        results = [_eval_condition(c, slot_dict) for c in cond["all"]]
        if any(r[0] == "fail" for r in results):
            return "fail", "group_all_failed"
        if any(r[0] == "unknown" for r in results):
            return "unknown", "group_all_incomplete"
        return "pass", " & ".join(r[1] for r in results)

    if "any" in cond:
        results = [_eval_condition(c, slot_dict) for c in cond["any"]]
        passed = [r for r in results if r[0] == "pass"]
        if passed:
            return "pass", passed[0][1]
        if any(r[0] == "unknown" for r in results):
            return "unknown", "group_any_incomplete"
        return "fail", "group_any_failed"

    field = cond["field"]
    op = cond["op"]
    expected = cond["value"]
    actual = slot_dict.get(field)

    if actual is None:
        return "unknown", f"missing:{field}"

    # Normalize string comparisons cleanly
    if isinstance(actual, str) and isinstance(expected, str):
        actual_cmp = actual.strip().lower()
        expected_cmp = expected.strip().lower()
    else:
        actual_cmp = actual
        expected_cmp = expected

    if op == "eq":
        ok = actual_cmp == expected_cmp
    elif op == "neq":
        ok = actual_cmp != expected_cmp
    elif op == "gt":
        ok = actual_cmp > expected_cmp
    elif op == "gte":
        ok = actual_cmp >= expected_cmp
    elif op == "lt":
        ok = actual_cmp < expected_cmp
    elif op == "lte":
        ok = actual_cmp <= expected_cmp
    elif op == "in":
        expected_list = [x.lower() if isinstance(x, str) else x for x in expected]
        ok = actual_cmp in expected_list
    else:
        raise ValueError(f"Unsupported rule operator: {op}")

    return ("pass" if ok else "fail"), f"{field} {op} {expected}"


def evaluate_schemes(
    slots: CallerSlots,
    schemes: list[dict[str, Any]],
    language: str = "hi",
    stale_rule_days: int = 90,
    today: date | None = None,
) -> list[SchemeMatch]:
    """Deterministically evaluate all loaded YAML schemes against caller slots."""
    slot_dict = slots.model_dump()
    matches: list[SchemeMatch] = []

    for scheme in schemes:
        rules = scheme["eligibility_rules"]
        all_ok = True
        matched_traces: list[str] = []

        if "all" in rules:
            for cond in rules["all"]:
                status, trace = _eval_condition(cond, slot_dict)
                if status != "pass":
                    all_ok = False
                    break
                matched_traces.append(trace)

        if all_ok and "any" in rules:
            status, trace = _eval_condition({"any": rules["any"]}, slot_dict)
            if status != "pass":
                all_ok = False
            else:
                matched_traces.append(trace)

        if all_ok:
            stale = is_rule_stale(scheme, max_age_days=stale_rule_days, today=today)
            is_en = language == "en"
            disclaimer = scheme["disclaimer_en"] if is_en else scheme["disclaimer_hi"]
            if stale:
                stale_note = (
                    " (Note: This rule was last verified over 90 days ago — please confirm at e-Mitra or helpline 181.)"
                    if is_en
                    else " (Dhyan dein: yeh niyam 90 din se purana hai, najdeeki e-Mitra ya 181 par zaroor pakka karein.)"
                )
                disclaimer = disclaimer + stale_note

            matches.append(
                SchemeMatch(
                    scheme_id=scheme["id"],
                    name_en=scheme["name_en"],
                    name_hi=scheme["name_hi"],
                    level=scheme["level"],
                    source_url=scheme["source_url"],
                    last_verified=str(scheme["last_verified"]),
                    is_stale=stale,
                    disclaimer=disclaimer,
                    benefit_summary=scheme["benefit_summary_en"] if is_en else scheme["benefit_summary_hi"],
                    apply_route=dict(scheme["apply_route"]),
                    matched_rules=matched_traces,
                )
            )
    return matches


def next_missing_slot(slots: CallerSlots) -> str | None:
    """Decide the single highest-value missing question to ask next."""
    # Fast-path ordering tailored to caller's life situation
    if slots.occupation == "farmer":
        order = ["district", "land_hectares", "annual_income", "has_bank_account"]
    elif slots.has_disability is True:
        order = ["district", "annual_income", "existing_pension", "has_bank_account"]
    else:
        order = [
            "marital_status",
            "gender",
            "age",
            "district",
            "annual_income",
            "existing_pension",
            "has_bank_account",
        ]

    for field in order:
        if getattr(slots, field) is None:
            return field
    return None
