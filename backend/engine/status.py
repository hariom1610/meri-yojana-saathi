"""Application status lookup and rejection-to-recovery planner (e-Mitra + CPGRAMS / 181)."""

from __future__ import annotations

import re
from typing import Any, Optional


def lookup_application_status(
    application_number: str,
    mock_applications: dict[str, dict[str, Any]],
    rejection_reasons: dict[str, dict[str, Any]],
    language: str = "hi",
) -> dict[str, Any]:
    digits = re.sub(r"\D", "", application_number or "")
    # Match exact digits or trailing 8 digits
    record = mock_applications.get(digits) or mock_applications.get(digits[-8:])
    is_en = language == "en"

    if not record:
        return {
            "found": False,
            "application_number": digits or application_number,
            "summary": (
                f"Application number {digits} was not found in our pilot registry. Please verify the token number at your nearest e-Mitra or dial 181."
                if is_en
                else f"Aavedan number {digits} abhi registry mein nahi mila. Kripya e-Mitra par token number check karwayein ya 181 par call karein."
            ),
        }

    status = record["status"]
    reason_code = record.get("reason_code")
    recovery: Optional[dict[str, Any]] = None

    if status in {"REJECTED", "DELAYED"} and reason_code and reason_code in rejection_reasons:
        r = rejection_reasons[reason_code]
        recovery = {
            "reason_code": reason_code,
            "title": r["title_en"] if is_en else r["title_hi"],
            "explanation": r["explanation_en"] if is_en else r["explanation_hi"],
            "fix_steps": r["fix_steps_en"] if is_en else r["fix_steps_hi"],
            "corrected_docs": r["corrected_docs"],
            "grievance_route": r["grievance_route_en"] if is_en else r["grievance_route_hi"],
        }

    if status == "APPROVED":
        summary = (
            f"Good news! Application {record['display_id']} for {record['scheme_name_en']} is APPROVED as of {record['last_updated']}. Keep DBT active on your bank account."
            if is_en
            else f"Achhi khabar! Aapka {record['scheme_name_hi']} aavedan ({record['display_id']}) {record['last_updated']} ko PASS ho gaya hai. Bank khate mein DBT chalu rakhein."
        )
    elif recovery:
        summary = (
            f"Application {record['display_id']} ({record['scheme_name_en']}) is {status}. Reason: {recovery['explanation']}"
            if is_en
            else f"Aapka aavedan {record['display_id']} ({record['scheme_name_hi']}) abhi {status} hai. Kaaran: {recovery['explanation']}"
        )
    else:
        summary = (
            f"Application {record['display_id']} is currently {status} at {record['office']}."
            if is_en
            else f"Aapka aavedan {record['display_id']} abhi {record['office']} mein {status} hai."
        )

    return {
        "found": True,
        "application_number": record["display_id"],
        "scheme_id": record["scheme_id"],
        "scheme_name": record["scheme_name_en"] if is_en else record["scheme_name_hi"],
        "status": status,
        "office": record["office"],
        "last_updated": record["last_updated"],
        "summary": summary,
        "recovery": recovery,
    }
