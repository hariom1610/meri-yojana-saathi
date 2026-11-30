"""8-stage voice dialogue state machine with full edge-case & safety handling."""

from __future__ import annotations

import re
import uuid
from typing import Any
from backend.config import Settings
from backend.models import CallSession, CallStage, TranscriptTurn
from backend.security.pii import hash_phone, scrub_caller_speech
from backend.security.rate_limit import CallRateLimiter, check_call_caps
from backend.storage.session_store import SessionStore
from backend.storage.consent_store import ConsentStore
from backend.adapters.llm_adapter import LLMAdapter
from backend.adapters.speech_adapter import SpeechAdapterRegistry
from backend.adapters.telephony_adapter import TelephonyAdapter
from backend.engine.rule_loader import KnowledgeBase
from backend.engine.eligibility import evaluate_schemes, next_missing_slot
from backend.engine.nlu import normalize_devanagari, parse_utterance
from backend.engine.checklist import build_checklist, format_sms_checklist
from backend.engine.kiosk import find_nearest_kiosk
from backend.engine.status import lookup_application_status

_ASCII_TO_DEVANAGARI_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")

_TTS_PHRASE_TO_DEVANAGARI: list[tuple[str, str]] = [
    ("Meri Yojana Saathi", "मेरी योजना साथी"),
    ("Yojana Saathi", "योजना साथी"),
    ("Sarkari yojana", "सरकारी योजना"),
    ("Mukhyamantri Ekal Nari Samman", "मुख्यमंत्री एकल नारी सम्मान"),
    ("Mukhyamantri Vriddhajan Samman", "मुख्यमंत्री वृद्धजन सम्मान"),
    ("Mukhyamantri Vishesh Yogyajan", "मुख्यमंत्री विशेष योग्यजन"),
    ("Rajasthan Palanhar Yojana", "राजस्थान पालनहार योजना"),
    ("Pradhan Mantri Kisan Samman Nidhi", "प्रधानमंत्री किसान सम्मान निधि"),
    ("Rashtriya Khadya Suraksha", "राष्ट्रीय खाद्य सुरक्षा"),
    ("Vidhwa Pension Yojana", "विधवा पेंशन योजना"),
    ("vidhwa pension", "विधवा पेंशन"),
    ("vriddhavastha pension", "वृद्धावस्था पेंशन"),
    ("divyang pension", "दिव्यांग पेंशन"),
    ("Pension Yojana", "पेंशन योजना"),
    ("Rashan Yojana", "राशन योजना"),
    ("Mrityu Praman Patra", "मृत्यु प्रमाण पत्र"),
    ("Divyangta Praman Patra", "दिव्यांगता प्रमाण पत्र"),
    ("Adhyayan Praman Patra", "अध्ययन प्रमाण पत्र"),
    ("Aay Praman Patra", "आय प्रमाण पत्र"),
    ("Janm Praman", "जन्म प्रमाण"),
    ("Praman Patra", "प्रमाण पत्र"),
    ("Jan Aadhaar Card", "जन आधार कार्ड"),
    ("Jan Aadhaar", "जन आधार"),
    ("Aadhaar Card", "आधार कार्ड"),
    ("Aadhaar", "आधार"),
    ("Bank Passbook", "बैंक पासबुक"),
    ("bank passbook", "बैंक पासबुक"),
    ("bank khata", "बैंक खाता"),
    ("Voter ID", "वोटर आईडी"),
    ("Jamabandi / Khasra Nakal", "जमाबंदी खसरा नकल"),
    ("Gram Panchayat", "ग्राम पंचायत"),
    ("Panchayat Samiti", "पंचायत समिति"),
    ("Nagar Nigam", "नगर निगम"),
    ("e-Mitra", "ई-मित्र"),
    ("kya aapke paas", "क्या आपके पास"),
    ("haan ya nahi boliye", "हाँ या नहीं बोलिए"),
    ("haan ya nahi", "हाँ या नहीं"),
    ("haan ya na bolo", "हाँ या ना बोलो"),
    ("main Yojana Saathi hoon", "मैं योजना साथी हूँ"),
    ("note kar liya", "नोट कर लिया"),
    ("kagazat check karein", "कागज़ात चेक करें"),
    ("koi paisa nahi lagta", "कोई पैसा नहीं लगता"),
    ("samajik nyay vibhag", "सामाजिक न्याय विभाग"),
    ("khadya vibhag", "खाद्य विभाग"),
    ("krishi vibhag", "कृषि विभाग"),
    ("missed call", "मिस्ड कॉल"),
    ("check status", "चेक स्टेटस"),
]

_TTS_WORD_TO_DEVANAGARI: dict[str, str] = {
    "namaste": "नमस्ते",
    "ram": "राम",
    "sa": "सा",
    "main": "मैं",
    "hoon": "हूँ",
    "hai": "है",
    "hain": "हैं",
    "ho": "हो",
    "tha": "था",
    "thi": "थी",
    "the": "थे",
    "aap": "आप",
    "aapka": "आपका",
    "aapki": "आपकी",
    "aapke": "आपके",
    "aapko": "आपको",
    "aapne": "आपने",
    "thari": "थारी",
    "tharo": "थारो",
    "thare": "थारे",
    "apno": "अपनो",
    "apna": "अपना",
    "apni": "अपनी",
    "apne": "अपने",
    "hum": "हम",
    "hamare": "हमारे",
    "hamaro": "हमारो",
    "humne": "हमने",
    "maine": "मैंने",
    "mujhe": "मुझे",
    "mera": "मेरा",
    "meri": "मेरी",
    "mere": "मेरे",
    "ka": "का",
    "ki": "की",
    "ke": "के",
    "ko": "को",
    "se": "से",
    "mein": "में",
    "me": "में",
    "par": "पर",
    "aur": "और",
    "ya": "या",
    "toh": "तो",
    "hi": "ही",
    "bhi": "भी",
    "nahi": "नहीं",
    "na": "ना",
    "koni": "कोनी",
    "haan": "हाँ",
    "ji": "जी",
    "dhanyavaad": "धन्यवाद",
    "ghano": "घणो",
    "theek": "ठीक",
    "badhiya": "बढ़िया",
    "kripya": "कृपया",
    "chhe": "छे",
    "kya": "क्या",
    "kai": "काई",
    "kaunsi": "कौनसी",
    "koonse": "कूनसे",
    "kitni": "कितनी",
    "kitna": "कितना",
    "kis": "किस",
    "kisi": "किसी",
    "koi": "कोई",
    "kuch": "कुछ",
    "sab": "सब",
    "sabhi": "सभी",
    "sara": "सारा",
    "saro": "सारो",
    "bhasha": "भाषा",
    "baat": "बात",
    "karenge": "करेंगे",
    "karunga": "करूँगा",
    "karo": "करो",
    "kariye": "करिए",
    "karein": "करें",
    "karega": "करेगा",
    "karego": "करेगो",
    "hogi": "होगी",
    "hoga": "होगा",
    "hoti": "होती",
    "hota": "होता",
    "devaanga": "देवांगा",
    "batayein": "बताएं",
    "bataiye": "बताइए",
    "batao": "बताओ",
    "bataunga": "बताऊँगा",
    "boliye": "बोलिए",
    "bolo": "बोलो",
    "bol": "बोल",
    "ryo": "र्यो",
    "jaankari": "जानकारी",
    "madad": "मदद",
    "paristhiti": "परिस्थिति",
    "umra": "उम्र",
    "umar": "उमर",
    "saal": "साल",
    "baras": "बरस",
    "zile": "ज़िले",
    "kota": "कोटा",
    "jaipur": "जयपुर",
    "ladpura": "लाडपुरा",
    "sangod": "सांगोद",
    "kaithoon": "कैथून",
    "sanganer": "सांगानेर",
    "bassi": "बस्सी",
    "amer": "आमेर",
    "shadishuda": "शादीशुदा",
    "avivahit": "अविवाहित",
    "jeevansathi": "जीवनसाथी",
    "pati": "पति",
    "guzar": "गुज़र",
    "gaye": "गए",
    "gya": "गया",
    "parivar": "परिवार",
    "ghar": "घर",
    "salana": "सालाना",
    "aay": "आय",
    "kamai": "कमाई",
    "lagbhag": "लगभग",
    "khud": "खुद",
    "bank": "बैंक",
    "khata": "खाता",
    "khato": "खातो",
    "sarkari": "सरकारी",
    "yojana": "योजना",
    "yojanaayein": "योजनाएं",
    "pension": "पेंशन",
    "milti": "मिलती",
    "mil": "मिल",
    "sakti": "सकती",
    "sakte": "सकते",
    "sako": "सको",
    "kheti": "खेती",
    "zameen": "ज़मीन",
    "bigha": "बीघा",
    "hectare": "हेक्टेयर",
    "mahila": "महिला",
    "mahilaon": "महिलाओं",
    "purush": "पुरुष",
    "bacche": "बच्चे",
    "bacchon": "बच्चों",
    "vidhwa": "विधवा",
    "divyang": "दिव्यांग",
    "kisan": "किसान",
    "list": "लिस्ट",
    "phone": "फ़ोन",
    "sms": "एसएमएस",
    "bhej": "भेज",
    "doon": "दूँ",
    "number": "नंबर",
    "aavedak": "आवेदक",
    "aavedan": "आवेदन",
    "akele": "अकेले",
    "anko": "अंकों",
    "jaise": "जैसे",
    "otp": "ओटीपी",
    "pin": "पिन",
    "mat": "मत",
    "dijiye": "दीजिए",
    "dijo": "दीजो",
    "maange": "मांगे",
    "surakshit": "सुरक्षित",
    "rahein": "रहें",
    "turant": "तुरंत",
    "muft": "मुफ़्त",
    "call": "कॉल",
    "aage": "आगे",
    "jari": "जारी",
    "rakhein": "रखें",
    "aawaz": "आवाज़",
    "saaf": "साफ़",
    "aayi": "आई",
    "aa": "आ",
    "rahi": "रही",
    "dheere": "धीरे",
    "dobara": "दोबारा",
    "hindi": "हिंदी",
    "english": "अंग्रेजी",
    "status": "स्टेटस",
    "helpline": "हेल्पलाइन",
    "chinta": "चिंता",
    "fikar": "फ़िकर",
    "sahayak": "सहायक",
    "subah": "सुबह",
    "raat": "रात",
    "beech": "बीच",
    "abhi": "अभी",
    "di": "दी",
    "gayi": "गई",
    "seedhi": "सीधी",
    "match": "मैच",
    "hui": "हुई",
    "najdeeki": "नज़दीकी",
    "zaroor": "ज़रूर",
    "check": "चेक",
    "karwayein": "करवाएं",
    "delete": "डिलीट",
    "kar": "कर",
    "diya": "दिया",
    "diyo": "दियो",
    "kagaz": "कागज़",
    "kaagaz": "कागज़",
    "kagazat": "कागज़ात",
    "taiyaar": "तैयार",
    "banwane": "बनवाने",
    "honge": "होंगे",
    "tareeka": "तरीका",
    "baad": "बाद",
    "ise": "इसे",
    "dhyan": "ध्यान",
    "dein": "दें",
    "naam": "नाम",
    "spelling": "स्पेलिंग",
    "bilkul": "बिल्कुल",
    "ek": "एक",
    "jaisi": "जैसी",
    "honi": "होनी",
    "chahiye": "चाहिए",
    "samay": "समय",
    "seema": "सीमा",
    "poori": "पूरी",
    "sambhal": "संभाल",
    "rakhi": "रखी",
    "wahin": "वहीं",
    "badhte": "बढ़ते",
    "pichhli": "पिछली",
    "kat": "कट",
    "niyamon": "नियमों",
    "hisab": "हिसाब",
    "faisla": "फ़ैसला",
    "vibhag": "विभाग",
    "pakka": "पक्का",
    "labh": "लाभ",
    "sakta": "सकता",
    "patra": "पात्र",
    "sambandhit": "संबंधित",
    "bheja": "भेजा",
    "din": "दिन",
    "batane": "बताने",
    "agar": "अगर",
    "dekhna": "देखना",
    "shikayat": "शिकायत",
    "karne": "करने",
    "sudhari": "सुधारी",
    "lagaya": "लगाया",
    "mila": "मिला",
    "mili": "मिली",
    "samajh": "समझ",
    "maaf": "माफ़",
    "kijiye": "कीजिए",
    "aasan": "आसान",
    "sirf": "सिर्फ़",
    "use": "यूज़",
    "save": "सेव",
    "kiya": "किया",
    "kiye": "किए",
    "wala": "वाला",
    "wale": "वाले",
    "wali": "वाली",
    "ke": "के",
    "khali": "खाली",
    "kaam": "काम",
    "aavegi": "आवेगी",
    "bhar": "भर",
    "hove": "होवे",
    "paas": "पास",
    "dekhni": "देखनी",
    "rupya": "रुपया",
    "laage": "लागे",
    "khul": "खुल",
    "button": "बटन",
    "dabao": "दबाओ",
    "dabayein": "दबाएं",
    "chalu": "चालू",
    "naya": "नया",
    "purana": "पुराना",
    "rashan": "राशन",
    "card": "कार्ड",
    "shulk": "शुल्क",
    "rasid": "रसीद",
    "extra": "एक्स्ट्रा",
    "rishwat": "रिश्वत",
    "sachiv": "सचिव",
    "hospital": "अस्पताल",
    "aspatal": "अस्पताल",
    "shakha": "शाखा",
    "kendra": "केंद्र",
    "sakhi": "सखी",
    "liye": "लिए",
    "yeh": "यह",
    "chahte": "चाहते",
    "rehte": "रहते",
    "praman": "प्रमाण",
    "ab": "अब",
    "banwayein": "बनवाएं",
    "janm": "जन्म",
    "tithi": "तिथि",
    "bhawan": "भवन",
    "bolein": "बोलें",
    "sadasyon": "सदस्यों",
    "office": "ऑफिस",
    "checklist": "चेकलिस्ट",
}


def to_devanagari_tts(text: str, lang: str = "hi") -> str:
    """Sanitize metadata/URLs and convert Romanized Hindi/Hadoti text to Devanagari for natural hi-IN TTS."""
    if not text:
        return ""
    cleaned = re.sub(r"^(?:Kagaz|Document)\s*\d+\/\d+:\s*", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:Kagaz|Document)\s*\d+\/\d+:\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bPaper\s*\d+\s*of\s*\d+:\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"https?://\S+", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\([^)]*\)", "", cleaned)
    cleaned = re.sub(r"\s+([,.?!;:])", r"\1", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()

    if lang not in {"hi", "hadoti"}:
        return cleaned

    out = cleaned
    for phrase, dev in _TTS_PHRASE_TO_DEVANAGARI:
        out = re.sub(rf"\b{re.escape(phrase)}\b", dev, out, flags=re.IGNORECASE)

    def _replace_word(match: re.Match[str]) -> str:
        w = match.group(0)
        return _TTS_WORD_TO_DEVANAGARI.get(w.lower(), w)

    out = re.sub(r"\b[A-Za-z]+\b", _replace_word, out)
    out = out.translate(_ASCII_TO_DEVANAGARI_DIGITS)
    return re.sub(r"\s{2,}", " ", out).strip()


class DialogueOrchestrator:
    """Coordinates call lifecycle, deterministic tools, privacy rules, and fallbacks."""

    def __init__(
        self,
        settings: Settings,
        kb: KnowledgeBase,
        sessions: SessionStore,
        consent_store: ConsentStore,
        rate_limiter: CallRateLimiter,
        llm: LLMAdapter,
        speech: SpeechAdapterRegistry,
        telephony: TelephonyAdapter,
    ):
        self.settings = settings
        self.kb = kb
        self.sessions = sessions
        self.consent_store = consent_store
        self.rate_limiter = rate_limiter
        self.llm = llm
        self.speech = speech
        self.telephony = telephony

    def _add_turn(
        self,
        session: CallSession,
        speaker: str,
        text: str,
        confidence: float = 1.0,
        slow_mode: bool = False,
    ) -> None:
        session.transcript.append(
            TranscriptTurn(
                speaker=speaker,
                text=text,
                language=session.language,
                stage=session.stage,
                confidence=confidence,
                slow_mode=slow_mode,
            )
        )
        if speaker == "bot":
            session.last_bot_reply = text

    def _finalize(self, session: CallSession, caller_text: str, bot_reply: str, slow: bool = False) -> CallSession:
        session.tokens_used += self.llm.estimate_turn_tokens(caller_text, bot_reply)
        self._add_turn(session, "bot", bot_reply, slow_mode=slow)
        self.sessions.save(session)
        self.consent_store.persist_if_consented(session)
        return session

    def start_call(
        self,
        phone_number: str,
        call_type: str = "inbound",
        language_hint: str | None = None,
        simulate_outage: bool = False,
    ) -> tuple[CallSession | None, str | None]:
        phone_h = hash_phone(phone_number, self.settings.phone_hash_salt)
        allowed, used = self.rate_limiter.check_and_increment(phone_h)
        if not allowed:
            return None, (
                f"Daily limit reached ({used}/{self.settings.max_calls_per_day} calls today). "
                "Please call back tomorrow or dial 181 for urgent help."
            )

        lang = language_hint if language_hint in self.kb.i18n else "hi"
        session = CallSession(
            session_id=str(uuid.uuid4())[:12],
            phone_hash=phone_h,
            language=lang,
            ai_outage_mode=simulate_outage,
        )
        session._raw_phone = phone_number or ""

        # Outage mode starts directly on scripted keypad menu — never a dead line
        if simulate_outage:
            session.stage = CallStage.KEYPAD_FALLBACK
            reply = (
                "Speech/AI service is temporarily unavailable. "
                + self.kb.t(lang, "dtmf_fallback")
            )
            return self._finalize(session, "", reply), None

        # 7-day follow-up callback enforces shared-phone privacy check first!
        if call_type == "seven_day_followup":
            saved = self.consent_store.load_by_phone_hash(phone_h)
            if saved:
                session.language = saved["language"]
                session.consent_given = True
            session.stage = CallStage.FOLLOW_UP
            session.pending_privacy_check = True
            reply = (
                "Namaste, main Yojana Saathi se 7-din follow-up call kar raha hoon. "
                + self.kb.t(session.language, "privacy_check")
            )
            return self._finalize(session, "", reply), None

        # Missed-call callback or standard toll-free inbound greeting
        prefix = "Aapki missed call mili thi. " if call_type == "missed_call_callback" else ""
        reply = prefix + self.kb.t(lang, "greeting")
        session.stage = CallStage.GREETING
        return self._finalize(session, "", reply), None

    def _awaiting_field(self, session: CallSession) -> str | None:
        if session.stage == CallStage.UNDERSTAND:
            return next_missing_slot(session.slots)
        if session.stage == CallStage.APPLY:
            return "family_phone"
        if session.stage in {CallStage.FOLLOW_UP, CallStage.REJECTION}:
            return "application_number"
        return None

    def handle_turn(
        self,
        session_id: str,
        raw_text: str,
        confidence: float = 0.95,
        simulate_outage: bool = False,
    ) -> CallSession:
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError("Session not found or expired (30-min TTL).")

        if session.ended:
            return session

        # Check 6-minute duration and 4,000-token call caps
        within_caps, cap_reason = check_call_caps(
            session.started_at,
            session.tokens_used,
            self.settings.max_call_seconds,
            self.settings.max_token_budget,
        )
        if not within_caps:
            session.ended = True
            session.stage = CallStage.ENDED
            session.end_reason = cap_reason
            cb = self.telephony.schedule_callback(days_ahead=0, reason=f"resume_after_{cap_reason}")
            session.callbacks.append(cb)
            reply = (
                "Is call ka samay seema poori ho gayi hai. Humne aapki list surakshit rakhi hai "
                "(agar aapne consent diya hai) aur 9 AM se 9 PM ke beech callback kar sakte hain."
            )
            return self._finalize(session, "", reply)

        # Outage toggle mid-call -> graceful scripted keypad fallback
        if simulate_outage or session.ai_outage_mode:
            session.ai_outage_mode = True
            session.stage = CallStage.KEYPAD_FALLBACK
            self._add_turn(session, "caller", raw_text or "[audio]", confidence=confidence)
            reply = self.kb.t(session.language, "dtmf_fallback")
            return self._finalize(session, raw_text, reply)

        # Step 1: Scrub PII & check prompt injection BEFORE storing or logging anything
        scrub = scrub_caller_speech(raw_text)
        cleaned_text = scrub.cleaned_text.strip()
        self._add_turn(session, "caller", cleaned_text or "[silence/noise]", confidence=confidence)

        # Step 2: Noise / Silence escalation (re-ask slower -> DTMF keypad -> human callback)
        if not cleaned_text or cleaned_text.lower() in {"[noise]", "[silence]", "..."}:
            session.silence_strikes += 1
            if session.silence_strikes == 1:
                return self._finalize(session, "", self.kb.t(session.language, "silence_retry"), slow=True)
            if session.silence_strikes == 2:
                session.stage = CallStage.KEYPAD_FALLBACK
                return self._finalize(session, "", self.kb.t(session.language, "dtmf_fallback"))
            cb = self.telephony.schedule_callback(days_ahead=0, reason="human_helpline_noise_fallback")
            session.callbacks.append(cb)
            session.stage = CallStage.ENDED
            session.ended = True
            session.end_reason = "human_helpline_callback"
            return self._finalize(session, "", self.kb.t(session.language, "helpline_scheduled"))

        session.silence_strikes = 0

        # Step 3: Prompt injection guardrail (untrusted speech can NEVER change rules)
        if scrub.injection_detected:
            reply = (
                "Main sirf sarkari niyamon ke hisab se jaankari de sakta hoon; "
                "yojana ki patrata vibhag ke niyamon se hi tay hoti hai. "
                "Kripya apni sahi jaankari batayein ya 'status' bolein."
            )
            return self._finalize(session, cleaned_text, reply)

        # Step 4: Scam & PII disclosure guardrail
        scam_prefix = ""
        if scrub.had_sensitive_disclosure:
            session.scam_warnings_issued += 1
            scam_prefix = self.kb.t(session.language, "scam_warning") + " "

        # Parse NLU
        awaiting = self._awaiting_field(session)
        nlu = parse_utterance(cleaned_text, session.slots, awaiting_field=awaiting)

        # Step 5: Right to Erasure (DPDP Act 2023)
        if nlu.is_delete_request:
            self.consent_store.delete_caller_data(session.phone_hash)
            session.consent_given = False
            session.checklist = []
            session.sms_log = []
            return self._finalize(session, cleaned_text, self.kb.t(session.language, "deleted_ok"))

        # Step 6: Distress priority override (181 & 112 FIRST)
        if nlu.is_distress:
            session.distress_triggered = True
            return self._finalize(session, cleaned_text, self.kb.t(session.language, "distress_help"))

        # Step 7: Interruption / "Dobara bolo" -> repeat previous turn slower
        if nlu.is_repeat_request and session.last_bot_reply:
            prefix = "Dheere dobara bol raha hoon: " if session.language != "en" else "Repeating slowly: "
            return self._finalize(session, cleaned_text, prefix + session.last_bot_reply, slow=True)

        # Step 8: Explicit language switch anytime ("Marwari mein bolo", "Tamil", "English")
        if nlu.explicit_language_switch:
            session.language = nlu.explicit_language_switch
            if session.stage == CallStage.GREETING:
                session.stage = CallStage.CONSENT
                return self._finalize(session, cleaned_text, scam_prefix + self.kb.t(session.language, "consent_ask"))

        # Step 9: Pending low-confidence confirmation resolution
        if session.pending_confirmation:
            pending_text = session.pending_confirmation["text"]
            session.pending_confirmation = None
            if nlu.is_yes:
                # Re-process confirmed utterance at high confidence
                nlu = parse_utterance(pending_text, session.slots, awaiting_field=awaiting)
                cleaned_text = normalize_devanagari(pending_text).strip() or pending_text
            else:
                # Fall back dialect -> nearest major language -> Hindi
                fallback_lang = self.speech.resolve_fallback_language(session.language)
                session.language = fallback_lang
                reply = (
                    "Maaf kijiye, main aasan Hindi mein baat karta hoon. Kripya apni baat dheere dobara bolein."
                    if fallback_lang == "hi"
                    else "Sorry, let us try again slowly. Please repeat your answer."
                )
                return self._finalize(session, cleaned_text, reply, slow=True)

        # Step 10: Low speech confidence (< 0.6) -> repeat what was heard and ask haan/nahi
        if confidence < 0.6:
            session.pending_confirmation = {"text": cleaned_text}
            reply = (
                f"Kya aapne kaha: '{cleaned_text}'? Haan ya nahi boliye."
                if session.language != "en"
                else f"Did you say: '{cleaned_text}'? Please say yes or no."
            )
            return self._finalize(session, cleaned_text, scam_prefix + reply, slow=True)

        # Step 11: Contradiction resolution (never guess if age/district changes)
        if session.pending_contradiction:
            field_name = session.pending_contradiction["field"]
            new_val = session.pending_contradiction["new_value"]
            old_val = session.pending_contradiction["old_value"]
            session.pending_contradiction = None
            normalized_reply = normalize_devanagari(cleaned_text).lower()
            if nlu.is_yes or str(new_val).lower() in normalized_reply:
                setattr(session.slots, field_name, new_val)
            elif nlu.is_no or str(old_val).lower() in normalized_reply:
                setattr(session.slots, field_name, old_val)
        elif nlu.contradictions:
            c = nlu.contradictions[0]
            session.pending_contradiction = c
            reply = (
                f"Pehle aapne {c['field']} '{c['old_value']}' bataya tha, ab '{c['new_value']}' kaha. "
                f"Kya '{c['new_value']}' sahi hai? Haan ya nahi boliye."
                if session.language != "en"
                else f"Earlier you said {c['field']} is {c['old_value']}, now {c['new_value']}. Is {c['new_value']} correct? Yes or no."
            )
            return self._finalize(session, cleaned_text, scam_prefix + reply)

        # Step 12: Apply newly extracted slots
        for k, v in nlu.extracted_slots.items():
            setattr(session.slots, k, v)

        # Step 13: Jump to Status / Rejection flow anytime caller asks for status
        if nlu.is_status_intent and session.stage not in {CallStage.FOLLOW_UP, CallStage.REJECTION}:
            session.stage = CallStage.FOLLOW_UP
            if not session.privacy_confirmed:
                session.pending_privacy_check = True
                return self._finalize(session, cleaned_text, scam_prefix + self.kb.t(session.language, "privacy_check"))

        # Step 14: Stage-by-stage state machine
        reply = self._advance_stage(session, cleaned_text, nlu)
        return self._finalize(session, cleaned_text, scam_prefix + reply)

    def _advance_stage(self, session: CallSession, text: str, nlu: Any) -> str:
        lang = session.language

        # --- STAGE 1: GREETING -> CONSENT ---
        if session.stage == CallStage.GREETING:
            if nlu.detected_language:
                session.language = nlu.detected_language
                lang = session.language
            session.stage = CallStage.CONSENT
            # If caller already spoke their life problem in turn 1, remember slots and still ask consent
            return self.kb.t(lang, "consent_ask")

        # --- STAGE 2: CONSENT -> UNDERSTAND ---
        if session.stage == CallStage.CONSENT:
            if nlu.is_no:
                session.consent_given = False
                session.stage = CallStage.UNDERSTAND
                missing = next_missing_slot(session.slots)
                if session.slots.marital_status or session.slots.age or session.slots.occupation:
                    return self.kb.t(lang, "consent_no") + " " + self._question_for_slot(lang, missing)
                return self.kb.t(lang, "consent_no")
            session.consent_given = True
            session.stage = CallStage.UNDERSTAND
            if session.slots.marital_status or session.slots.age or session.slots.occupation:
                return self._continue_understand(session)
            return self.kb.t(lang, "consent_yes")

        # --- STAGE 3: UNDERSTAND -> SUGGEST ---
        if session.stage == CallStage.UNDERSTAND:
            return self._continue_understand(session)

        # --- STAGE 4: SUGGEST -> PAPERS ---
        if session.stage == CallStage.SUGGEST:
            if nlu.is_no:
                return self._move_to_apply(session)
            session.stage = CallStage.PAPERS
            session.current_doc_index = 0
            return self._ask_current_document(session)

        # --- STAGE 5: PAPERS -> APPLY ---
        if session.stage == CallStage.PAPERS:
            ack = ""
            if session.checklist and session.current_doc_index < len(session.checklist):
                doc = session.checklist[session.current_doc_index]
                doc_name = doc.name_en if lang == "en" else doc.name_hi
                if nlu.is_yes:
                    doc.status = "have"
                    ack = (
                        f"Great, noted that you have {doc_name}. "
                        if lang == "en"
                        else f"Badhiya, {doc_name} note kar liya. "
                    )
                else:
                    doc.status = "missing"
                    ack = (
                        f"Okay, noted {doc_name} is missing—I will tell you how to get it shortly. "
                        if lang == "en"
                        else f"Theek hai, {doc_name} nahi hai—ise banwane ka tareeka baad mein bataunga. "
                    )
                session.current_doc_index += 1
            if session.current_doc_index < len(session.checklist):
                return ack + self._ask_current_document(session)
            return ack + self._move_to_apply(session)

        # --- STAGE 6: APPLY (Kiosk + SMS + 7-day callback) ---
        if session.stage == CallStage.APPLY:
            if nlu.family_phone:
                sms_body = format_sms_checklist(
                    session.matched_schemes, session.checklist, session.selected_kiosk, lang
                )
                msg = self.telephony.send_checklist_sms(nlu.family_phone, sms_body)
                session.sms_log.append(msg)
                cb = self.telephony.schedule_callback(days_ahead=7, reason="seven_day_application_followup")
                session.callbacks.append(cb)
                session.stage = CallStage.FOLLOW_UP
                if lang == "en":
                    return (
                        f"I sent the checklist SMS to number ending {msg.to_masked[-4:]}. "
                        f"I will also call back in 7 days ({cb.scheduled_window}). "
                        "You can also say 'check status' anytime with your application number."
                    )
                return (
                    f"Maine aapki checklist SMS number {msg.to_masked} par bhej di hai. "
                    f"7 din baad ({cb.scheduled_window}) main status batane call karunga. "
                    "Agar abhi kisi aavedan ka status dekhna ho toh 'status' bolein."
                )
            if nlu.is_no:
                cb = self.telephony.schedule_callback(days_ahead=7, reason="seven_day_application_followup")
                session.callbacks.append(cb)
                session.stage = CallStage.FOLLOW_UP
                return (
                    "Theek hai, SMS nahi bheja. 7 din baad main status ke liye call karunga. "
                    "Kya abhi koi aavedan status check karna hai?"
                    if lang != "en"
                    else "Okay, no SMS sent. I will follow up in 7 days. Would you like to check an application status now?"
                )
            return self.kb.t(lang, "ask_family_phone")

        # --- STAGE 7 & 8: FOLLOW_UP & REJECTION RECOVERY ---
        if session.stage in {CallStage.FOLLOW_UP, CallStage.REJECTION}:
            if session.pending_privacy_check:
                session.pending_privacy_check = False
                if nlu.is_no:
                    cb = self.telephony.schedule_callback(days_ahead=0, reason="private_callback_requested")
                    session.callbacks.append(cb)
                    return (
                        "Koi baat nahi, aapki privacy zaroori hai. Hum baad mein (9 AM - 9 PM) call karenge jab aap akele hon."
                        if lang != "en"
                        else "Understood, your privacy comes first. We will call back later between 9 AM and 9 PM when you are alone."
                    )
                session.privacy_confirmed = True
                if not session.slots.application_number:
                    return self.kb.t(lang, "ask_app_number")

            if not session.slots.application_number:
                return self.kb.t(lang, "ask_app_number")

            result = lookup_application_status(
                session.slots.application_number,
                self.kb.mock_applications,
                self.kb.rejection_reasons,
                lang,
            )
            session.status_lookup = result
            if result.get("recovery"):
                session.stage = CallStage.REJECTION
                session.rejection_recovery = result["recovery"]
                rec = result["recovery"]
                kiosk = find_nearest_kiosk(self.kb.kiosks, session.slots.district, session.slots.block)
                session.selected_kiosk = kiosk
                fix_preview = " ".join(f"{i+1}) {s}" for i, s in enumerate(rec["fix_steps"]))
                cb = self.telephony.schedule_callback(days_ahead=7, reason="post_rejection_fix_followup")
                session.callbacks.append(cb)
                if session._raw_phone:
                    sms_text = (
                        f"Meri Yojana Saathi | Fix Plan for {result['application_number']}: "
                        f"{rec['title']}. Docs: {', '.join(rec['corrected_docs'])}. "
                        f"Visit: {kiosk['name']}. Grievance: 181 / CPGRAMS (pgportal.gov.in)."
                    )
                    session.sms_log.append(self.telephony.send_checklist_sms(session._raw_phone, sms_text))
                    sms_note = "Humne sudhari hui list SMS kar di hai aur 7 din baad callback lagaya hai."
                else:
                    sms_note = "7 din baad callback lagaya hai."
                return (
                    f"{result['summary']} Theek karne ka tarika: {fix_preview} "
                    f"Shikayat ke liye: {rec['grievance_route']} "
                    f"{sms_note}"
                )

            return result["summary"] + (
                " Kya koi aur madad chahiye?" if lang != "en" else " Can I help you with anything else?"
            )

        return self.kb.t(lang, "dtmf_fallback")

    def _question_for_slot(self, lang: str, slot_name: str | None) -> str:
        mapping = {
            "age": "ask_age",
            "district": "ask_district",
            "marital_status": "ask_marital",
            "annual_income": "ask_income",
            "has_bank_account": "ask_bank",
            "existing_pension": "ask_existing_pension",
            "land_hectares": "ask_land",
            "gender": "ask_gender",
        }
        return self.kb.t(lang, mapping.get(slot_name or "", "consent_yes"))

    def _continue_understand(self, session: CallSession) -> str:
        lang = session.language
        missing = next_missing_slot(session.slots)
        if missing is not None:
            # Confirm key fact gently when age was just captured
            confirm = ""
            if session.slots.age and missing == "district":
                confirm = (
                    f"Aap {session.slots.age} saal ke/ki hain, theek hai. "
                    if lang != "en"
                    else f"Got it, you are {session.slots.age} years old. "
                )
            return confirm + self._question_for_slot(lang, missing)

        # All key slots collected -> run deterministic YAML eligibility engine!
        matches = evaluate_schemes(
            session.slots,
            self.kb.schemes,
            language=lang,
            stale_rule_days=self.settings.stale_rule_days,
        )
        session.matched_schemes = matches
        if not matches:
            session.stage = CallStage.APPLY
            session.selected_kiosk = find_nearest_kiosk(
                self.kb.kiosks, session.slots.district, session.slots.block
            )
            return self.kb.t(lang, "no_match")

        session.checklist = build_checklist(matches, self.kb.schemes)
        session.stage = CallStage.SUGGEST
        top = matches[0]
        listed_names = ", ".join(
            m.name_en if lang == "en" else m.name_hi for m in matches[:3]
        )
        if lang == "en":
            schemes_aloud = f" Matched schemes: {listed_names}."
        else:
            schemes_aloud = f" Patra yojanaayein: {listed_names}."
        return f"{top.disclaimer}{schemes_aloud} {self.kb.t(lang, 'next_step_papers')}"

    def _ask_current_document(self, session: CallSession) -> str:
        doc = session.checklist[session.current_doc_index]
        if session.language == "en":
            return f"Paper {session.current_doc_index + 1} of {len(session.checklist)}: Do you have {doc.name_en}? Say yes or no."
        return f"Kagaz {session.current_doc_index + 1}/{len(session.checklist)}: Kya aapke paas {doc.name_hi} hai? Haan ya nahi boliye."

    def _move_to_apply(self, session: CallSession) -> str:
        lang = session.language
        session.stage = CallStage.APPLY
        kiosk = find_nearest_kiosk(self.kb.kiosks, session.slots.district, session.slots.block)
        session.selected_kiosk = kiosk
        ready = [d for d in session.checklist if d.status == "have"]
        missing = [d for d in session.checklist if d.status != "have"]

        if lang == "en":
            ready_txt = (
                f"Ready papers: {', '.join(d.name_en for d in ready)}. "
                if ready
                else ""
            )
            miss_txt = (
                "Missing papers: "
                + "; ".join(f"{d.name_en} (get from {d.where_to_get_en})" for d in missing)
                + ". "
                if missing
                else "All key papers are ready! "
            )
            return (
                f"{ready_txt}{miss_txt}Warning: Check that your name and birth year spelling match across Aadhaar, Jan Aadhaar, and Bank Passbook. "
                f"Nearest e-Mitra: {kiosk['name']} ({kiosk['address_en']}). "
                + self.kb.t(lang, "ask_family_phone")
            )

        ready_txt = (
            f"Taiyaar kagaz: {', '.join(d.name_hi for d in ready)}. "
            if ready
            else ""
        )
        miss_txt = (
            "Yeh kagaz banwane honge: "
            + "; ".join(f"{d.name_hi} ({d.where_to_get_hi})" for d in missing)
            + ". "
            if missing
            else "Aapke sabhi zaroori kagaz taiyaar hain! "
        )
        return (
            f"{ready_txt}{miss_txt}Dhyan dein: Aadhaar, Jan Aadhaar aur bank passbook mein naam aur janm-tithi ki spelling bilkul ek jaisi honi chahiye. "
            f"Najdeeki e-Mitra: {kiosk['name']}, {kiosk['address_hi']}. "
            + self.kb.t(lang, "ask_family_phone")
        )

    def handle_dtmf(self, session_id: str, digit: str) -> CallSession:
        """Keypad menu handler for noisy homes, silence fallback, or AI outage mode."""
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError("Session not found.")
        self._add_turn(session, "caller", f"[Keypad: {digit}]")

        if digit == "1":
            session.language = "hi"
            session.ai_outage_mode = False
            session.stage = CallStage.CONSENT if session.consent_given is None else CallStage.UNDERSTAND
            reply = "Hindi chuni gayi. " + (
                self.kb.t("hi", "consent_ask") if session.consent_given is None else self.kb.t("hi", "consent_yes")
            )
            return self._finalize(session, digit, reply)
        if digit == "2":
            session.language = "en"
            session.ai_outage_mode = False
            session.stage = CallStage.CONSENT if session.consent_given is None else CallStage.UNDERSTAND
            reply = "English selected. " + (
                self.kb.t("en", "consent_ask") if session.consent_given is None else self.kb.t("en", "consent_yes")
            )
            return self._finalize(session, digit, reply)
        if digit == "3":
            session.ai_outage_mode = False
            session.stage = CallStage.FOLLOW_UP
            session.pending_privacy_check = True
            return self._finalize(session, digit, self.kb.t(session.language, "privacy_check"))
        if digit == "9":
            cb = self.telephony.schedule_callback(days_ahead=0, reason="dtmf_human_helpline")
            session.callbacks.append(cb)
            session.stage = CallStage.ENDED
            session.ended = True
            session.end_reason = "dtmf_human_callback"
            return self._finalize(session, digit, self.kb.t(session.language, "helpline_scheduled"))
        if digit == "0":
            return self._finalize(session, digit, session.last_bot_reply or self.kb.t(session.language, "dtmf_fallback"), slow=True)

        return self._finalize(session, digit, self.kb.t(session.language, "dtmf_fallback"))

    def drop_call(self, session_id: str) -> CallSession:
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError("Session not found.")
        session.dropped = True
        self._add_turn(session, "system", "Call dropped due to weak rural network signal.")
        self.sessions.save(session)
        self.consent_store.persist_if_consented(session)
        return session

    def resume_dropped_call(self, phone_number: str) -> tuple[CallSession, bool]:
        """Callback resumes saved checklist ONLY if caller consented; otherwise starts fresh."""
        phone_h = hash_phone(phone_number, self.settings.phone_hash_salt)
        saved = self.consent_store.load_by_phone_hash(phone_h)

        if not saved:
            sess, error = self.start_call(phone_number, call_type="missed_call_callback")
            if sess is None:
                raise PermissionError(error or "Daily limit reached.")
            return sess, False

        session = CallSession(
            session_id=str(uuid.uuid4())[:12],
            phone_hash=phone_h,
            language=saved["language"],
            stage=CallStage(saved["stage"]),
            consent_given=True,
        )
        from backend.models import CallerSlots, DocumentItem, SchemeMatch
        session.slots = CallerSlots(**saved["slots"])
        session.checklist = [DocumentItem(**d) for d in saved["checklist"]]
        session.matched_schemes = [SchemeMatch(**s) for s in saved["matched_schemes"]]
        session.selected_kiosk = saved["selected_kiosk"]

        reply = (
            "Namaste, pichhli call kat gayi thi. Aapki consent se maine aapki checklist aur jaankari sambhal kar rakhi thi — wahin se aage badhte hain!"
            if session.language != "en"
            else "Hello, our last call dropped. Because you consented, I resumed your saved checklist right where we left off!"
        )
        return self._finalize(session, "", reply), True

    def delete_data(self, session_id: str) -> dict[str, Any]:
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError("Session not found.")
        deleted_db = self.consent_store.delete_caller_data(session.phone_hash)
        session.consent_given = False
        session.checklist = []
        session.sms_log = []
        self._add_turn(session, "system", "DPDP Act 2023 erasure executed: consented records purged.")
        self.sessions.save(session)
        return {"deleted_db_records": deleted_db, "session": session}
