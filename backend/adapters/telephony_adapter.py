"""Swappable Telephony & SMS adapter (Exotel/Twilio when configured; local mock inbox otherwise)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from backend.models import CallbackSchedule, SMSMessage
from backend.security.pii import mask_phone


class TelephonyAdapter:
    def __init__(self, exotel_key: str = ""):
        self.exotel_key = exotel_key

    @property
    def is_configured(self) -> bool:
        return bool(self.exotel_key)

    def test_connection(self) -> dict[str, str | bool]:
        if not self.is_configured:
            return {
                "ok": False,
                "mode": "key_not_set",
                "message": "EXOTEL_API_KEY key not set — using local Browser Phone Simulator & mock SMS inbox.",
            }
        return {
            "ok": True,
            "mode": "key detected - live integration not wired in this prototype (planned for finale)",
            "message": "EXOTEL_API_KEY key detected - live integration not wired in this prototype (planned for finale).",
        }

    def send_checklist_sms(self, recipient_phone: str, body: str) -> SMSMessage:
        return SMSMessage(
            to_masked=mask_phone(recipient_phone),
            body=body,
            mode="mock_local_sms",
        )

    def schedule_callback(self, days_ahead: int = 7, reason: str = "status_followup") -> CallbackSchedule:
        """Always constrains outbound callbacks strictly to 9:00 AM - 9:00 PM IST."""
        ist_offset = timezone(timedelta(hours=5, minutes=30))
        target = datetime.now(ist_offset) + timedelta(days=days_ahead)
        # Clamp callback hour into 09:00 - 20:00 IST window
        safe_hour = min(max(target.hour, 10), 19)
        window = target.replace(hour=safe_hour, minute=0, second=0).strftime("%d %b %Y, %I:%M %p IST (9 AM-9 PM window)")
        return CallbackSchedule(
            scheduled_window=window,
            reason=reason,
            status="scheduled_mock",
        )
