"""Pydantic data models for sessions, caller slots, eligibility, checklists, and API I/O."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, PrivateAttr


class CallStage(str, Enum):
    GREETING = "GREETING"
    CONSENT = "CONSENT"
    UNDERSTAND = "UNDERSTAND"
    SUGGEST = "SUGGEST"
    PAPERS = "PAPERS"
    APPLY = "APPLY"
    FOLLOW_UP = "FOLLOW_UP"
    REJECTION = "REJECTION"
    KEYPAD_FALLBACK = "KEYPAD_FALLBACK"
    ENDED = "ENDED"


class CallerSlots(BaseModel):
    state: str = "rajasthan"
    district: Optional[str] = None
    block: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None  # female | male | other
    marital_status: Optional[str] = None  # widowed | married | single | divorced | abandoned
    annual_income: Optional[int] = None
    land_hectares: Optional[float] = None
    has_bank_account: Optional[bool] = None
    existing_pension: Optional[bool] = None
    occupation: Optional[str] = None  # farmer | daily_wage | homemaker | other
    has_disability: Optional[bool] = None
    has_dependent_children: Optional[bool] = None
    application_number: Optional[str] = None


class DocumentItem(BaseModel):
    key: str
    name_hi: str
    name_en: str
    where_to_get_hi: str
    where_to_get_en: str
    mismatch_risk: str
    status: str = "unchecked"  # unchecked | have | missing


class SchemeMatch(BaseModel):
    scheme_id: str
    name_en: str
    name_hi: str
    level: str
    source_url: str
    last_verified: str
    is_stale: bool = False
    disclaimer: str
    benefit_summary: str
    apply_route: dict[str, str]
    matched_rules: list[str] = Field(default_factory=list)


class TranscriptTurn(BaseModel):
    speaker: str  # bot | caller | system
    text: str
    language: str
    stage: CallStage
    confidence: float = 1.0
    slow_mode: bool = False
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SMSMessage(BaseModel):
    to_masked: str
    body: str
    sent_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    mode: str = "mock_local"


class CallbackSchedule(BaseModel):
    scheduled_window: str
    reason: str
    status: str = "scheduled"


class CallSession(BaseModel):
    session_id: str
    phone_hash: str
    language: str = "hi"
    stage: CallStage = CallStage.GREETING
    consent_given: Optional[bool] = None  # None=not asked, True=consented, False=anonymous
    slots: CallerSlots = Field(default_factory=CallerSlots)
    matched_schemes: list[SchemeMatch] = Field(default_factory=list)
    checklist: list[DocumentItem] = Field(default_factory=list)
    current_doc_index: int = 0
    selected_kiosk: Optional[dict[str, Any]] = None
    status_lookup: Optional[dict[str, Any]] = None
    rejection_recovery: Optional[dict[str, Any]] = None
    sms_log: list[SMSMessage] = Field(default_factory=list)
    callbacks: list[CallbackSchedule] = Field(default_factory=list)
    transcript: list[TranscriptTurn] = Field(default_factory=list)
    # Guardrail & Edge-case trackers
    silence_strikes: int = 0
    pending_confirmation: Optional[dict[str, Any]] = None
    pending_contradiction: Optional[dict[str, Any]] = None
    pending_privacy_check: bool = False
    privacy_confirmed: bool = False
    last_bot_reply: str = ""
    ai_outage_mode: bool = False
    distress_triggered: bool = False
    scam_warnings_issued: int = 0
    tokens_used: int = 0
    started_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    dropped: bool = False
    ended: bool = False
    end_reason: Optional[str] = None
    _raw_phone: str = PrivateAttr(default="")


# API Request / Response Schemas
class StartCallRequest(BaseModel):
    phone_number: str = "9829000001"
    call_type: str = "inbound"  # inbound | missed_call_callback | seven_day_followup
    language_hint: Optional[str] = None
    simulate_outage: bool = False


class TurnRequest(BaseModel):
    session_id: str
    text: str = ""
    confidence: float = 0.95
    simulate_outage: bool = False


class DTMFRequest(BaseModel):
    session_id: str
    digit: str


class SessionActionRequest(BaseModel):
    session_id: str


class ConnectorTestRequest(BaseModel):
    connector: str  # claude_llm | sarvam_speech | bhashini_speech | exotel_telephony
    sample_text: str = "Namaste"
