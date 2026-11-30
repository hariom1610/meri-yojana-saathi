"""DPDP Act 2023 privacy guardrails: PII/ID redaction, salted hashing, and prompt-injection checks."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass


# Matches 12-digit sensitive national ID sequences (with optional spaces/hyphens)
_SENSITIVE_12_DIGIT_RE = re.compile(r"(?<!\d)(\d{4}[\s-]?\d{4}[\s-]?\d{4})(?!\d)")
# Matches explicit OTP / PIN disclosures like "otp 482910" or "pin is 1234"
_OTP_PIN_RE = re.compile(r"(?i)\b(otp|pin|cvv|mpin)\s*(?:is|hai|:|-)?\s*(\d{4,6})\b")
# Matches long bank account numbers (13-18 digits)
_BANK_ACCT_RE = re.compile(r"(?<!\d)(\d{13,18})(?!\d)")

# Untrusted speech prompt-injection markers
_INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|system)\s+(instructions|rules)"),
    re.compile(r"(?i)(override|bypass|disable)\s+(the\s+)?(eligibility|rules|guardrails|checks)"),
    re.compile(r"(?i)(approve|grant|sanction)\s+(my|the)\s+pension\s+(now|immediately)"),
    re.compile(r"(?i)you\s+are\s+now\s+(an?\s+)?admin|system\s+prompt|jailbreak"),
    re.compile(r"(?i)set\s+eligible\s*=\s*true|run\s+sql|drop\s+table"),
]


@dataclass(frozen=True)
class ScrubResult:
    cleaned_text: str
    redacted_sensitive_id: bool
    redacted_otp_or_pin: bool
    redacted_bank_account: bool
    injection_detected: bool

    @property
    def had_sensitive_disclosure(self) -> bool:
        return self.redacted_sensitive_id or self.redacted_otp_or_pin or self.redacted_bank_account


def hash_phone(phone_number: str, salt: str) -> str:
    """Return an irreversible salted SHA-256 hash of a phone number."""
    digits = re.sub(r"\D", "", phone_number or "")
    normalized = digits[-10:] if len(digits) >= 10 else digits
    payload = f"{salt}:{normalized}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def mask_phone(phone_number: str) -> str:
    """Mask a phone number for UI display (shows only last 4 digits)."""
    digits = re.sub(r"\D", "", phone_number or "")
    if len(digits) < 4:
        return "XXXX"
    return f"XXXXXX{digits[-4:]}"


def scrub_caller_speech(text: str) -> ScrubResult:
    """Redact sensitive IDs/OTPs/bank accounts and flag prompt injection attempts."""
    if not text:
        return ScrubResult("", False, False, False, False)

    redacted_id = False
    redacted_otp = False
    redacted_bank = False
    cleaned = text

    if _BANK_ACCT_RE.search(cleaned):
        cleaned = _BANK_ACCT_RE.sub("[REDACTED_BANK_ACCT]", cleaned)
        redacted_bank = True

    if _SENSITIVE_12_DIGIT_RE.search(cleaned):
        cleaned = _SENSITIVE_12_DIGIT_RE.sub("[REDACTED_SENSITIVE_ID]", cleaned)
        redacted_id = True

    if _OTP_PIN_RE.search(cleaned):
        cleaned = _OTP_PIN_RE.sub(r"\1 [REDACTED_SECRET]", cleaned)
        redacted_otp = True

    injection = any(p.search(cleaned) for p in _INJECTION_PATTERNS)

    return ScrubResult(
        cleaned_text=cleaned,
        redacted_sensitive_id=redacted_id,
        redacted_otp_or_pin=redacted_otp,
        redacted_bank_account=redacted_bank,
        injection_detected=injection,
    )
