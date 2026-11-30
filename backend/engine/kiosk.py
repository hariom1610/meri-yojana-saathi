"""Nearest seeded e-Mitra kiosk matcher (Rajasthan: Kota & Jaipur blocks)."""

from __future__ import annotations

from typing import Any, Optional


def find_nearest_kiosk(
    kiosks: list[dict[str, Any]],
    district: Optional[str] = None,
    block: Optional[str] = None,
) -> dict[str, Any]:
    d = (district or "").strip().lower()
    b = (block or "").strip().lower()

    if b:
        for k in kiosks:
            if k["block"].lower() == b:
                return k
    if d:
        for k in kiosks:
            if k["district"].lower() == d:
                return k
    return kiosks[0]
