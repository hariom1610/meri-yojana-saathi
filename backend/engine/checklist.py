"""Document checklist builder, spelling-mismatch warning generator, and SMS formatter."""

from __future__ import annotations

from typing import Any
from backend.models import DocumentItem, SchemeMatch


def build_checklist(
    matched_schemes: list[SchemeMatch],
    all_schemes_raw: list[dict[str, Any]],
) -> list[DocumentItem]:
    """Merge required documents across matched schemes without duplicates."""
    raw_by_id = {s["id"]: s for s in all_schemes_raw}
    seen_keys: set[str] = set()
    items: list[DocumentItem] = []

    for match in matched_schemes:
        raw = raw_by_id.get(match.scheme_id)
        if not raw:
            continue
        for doc in raw.get("required_documents", []):
            key = doc["key"]
            if key in seen_keys:
                continue
            seen_keys.add(key)
            items.append(
                DocumentItem(
                    key=key,
                    name_hi=doc["name_hi"],
                    name_en=doc["name_en"],
                    where_to_get_hi=doc["where_to_get_hi"],
                    where_to_get_en=doc["where_to_get_en"],
                    mismatch_risk=doc["mismatch_risk"],
                    status="unchecked",
                )
            )
    return items


def format_sms_checklist(
    matched_schemes: list[SchemeMatch],
    checklist: list[DocumentItem],
    kiosk: dict[str, Any] | None,
    language: str = "hi",
) -> str:
    """Generate a concise family-readable SMS checklist with spelling mismatch warning."""
    scheme_names = ", ".join(
        (s.name_en if language == "en" else s.name_hi) for s in matched_schemes
    ) or "Sarkari Yojana"
    have_docs = [d for d in checklist if d.status == "have"]
    missing_docs = [d for d in checklist if d.status != "have"]

    lines = [f"Meri Yojana Saathi | Possible Scheme: {scheme_names} (Dept decides)"]
    if have_docs:
        names = ", ".join(d.name_en if language == "en" else d.name_hi for d in have_docs)
        lines.append(f"Ready Papers: {names}")
    if missing_docs:
        missing_str = "; ".join(
            f"{d.name_en if language == 'en' else d.name_hi} ({d.where_to_get_en if language == 'en' else d.where_to_get_hi})"
            for d in missing_docs
        )
        lines.append(f"Missing/To Check: {missing_str}")
    lines.append("IMPORTANT: Match exact Name & DOB spelling across Aadhaar, Jan Aadhaar & Bank Passbook before filing.")
    if kiosk:
        lines.append(f"Nearest e-Mitra: {kiosk['name']}, {kiosk['address_en']} ({kiosk['hours']})")
    lines.append("Govt schemes are FREE. Never share OTP/PIN or pay bribes. Helpline: 181.")
    return "\n".join(lines)
