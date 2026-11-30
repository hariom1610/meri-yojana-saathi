"""Deterministic multilingual & dialect NLU: slot extraction, intent, distress, and contradiction checks."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Optional
from backend.models import CallerSlots

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# Ordered multi-word phrases first, then single-word Devanagari -> Latin mappings.
_DEVANAGARI_PHRASE_MAP: list[tuple[str, str]] = [
    ("जन आधार", "jan aadhaar"),
    ("डेटा डिलीट", "data delete"),
    ("डाटा डिलीट", "data delete"),
    ("दोबारा बोलो", "dobara bolo"),
    ("खाना नहीं", "khana nahi"),
    ("नहीं आया", "nahi aaya"),
]

_DEVANAGARI_WORD_MAP: dict[str, str] = {
    "पति": "pati",
    "गुजर": "guzar",
    "गए": "gaye",
    "गये": "gaye",
    "साल": "saal",
    "बरस": "baras",
    "हां": "haan",
    "हांजी": "haanji",
    "जी": "haan",
    "नहीं": "nahi",
    "नही": "nahi",
    "ना": "na",
    "कोटा": "kota",
    "जयपुर": "jaipur",
    "विधवा": "vidhwa",
    "किसान": "kisan",
    "खेती": "kheti",
    "बीघा": "bigha",
    "हेक्टेयर": "hectare",
    "हजार": "hazar",
    "लाख": "lakh",
    "बैंक": "bank",
    "खाता": "khata",
    "पेंशन": "pension",
    "आधार": "aadhaar",
    "दिव्यांग": "divyang",
    "बच्चे": "bacche",
    "बच्चा": "bacche",
    "मजदूर": "mazdoor",
    "तलाक": "talak",
    "अकेला": "akele",
    "अकेली": "akele",
    "आवेदन": "aavedan",
    "स्टेटस": "status",
    "हिंदी": "hindi",
    "हिन्दी": "hindi",
    "अंग्रेजी": "english",
    "इंग्लिश": "english",
    "मराठी": "marathi",
    "तमिल": "tamil",
    "हाड़ौती": "hadoti",
    "हाडौती": "hadoti",
    "मारवाड़ी": "marwari",
    "राजस्थानी": "rajasthani",
    "मारपीट": "maarpeet",
    "भूखा": "bhookh",
    "भूख": "bhookh",
    "भूखे": "bhookh",
    "लाडपुरा": "ladpura",
    "सांगोद": "sangod",
    "कैथून": "kaithoon",
    "सांगानेर": "sanganer",
    "बस्सी": "bassi",
    "आमेर": "amer",
    "डिलीट": "delete",
    "डेटा": "data",
    "डाटा": "data",
    "हटाओ": "hatao",
    "दोबारा": "dobara",
    "बोलो": "bolo",
    "धीरे": "dheere",
    "रुका": "ruka",
    "अटका": "atka",
    "नामंजूर": "namanzoor",
    "हाल": "haal",
    "चेक": "check",
    "मेरे": "mere",
    "मेरा": "mera",
    "मेरी": "meri",
    "मैं": "main",
    "की": "ki",
    "का": "ka",
    "के": "ke",
    "हूं": "hoon",
    "हूँ": "hoon",
    "हैं": "hain",
    "है": "hai",
    "से": "se",
    "हो": "ho",
    "करो": "karo",
    "सेव": "save",
    "मत": "mat",
    "कोई": "koi",
    "खाना": "khana",
    "पैसा": "paisa",
    "पैसे": "paisa",
    "कमाई": "kamai",
    "आय": "aay",
    "जमीन": "zameen",
    "उम्र": "umra",
    "उमर": "umra",
    "नंबर": "number",
    "ठीक": "theek",
    "सही": "sahi",
    "बिल्कुल": "bilkul",
    "रुपए": "rupaye",
    "रुपये": "rupaye",
    "महीना": "mahina",
    "शादीशुदा": "shadishuda",
    "अविवाहित": "avivahit",
    "महिला": "mahila",
    "औरत": "aurat",
    "पुरुष": "purush",
    "आदमी": "aadmi",
    "कागज": "kagaz",
    "कागजात": "kagaz",
    "मदद": "madad",
    "योजना": "yojana",
    "और": "aur",
    "आया": "aaya",
}


def normalize_devanagari(text: str) -> str:
    """Convert Devanagari digits/words into the Latin tokens expected by deterministic regexes."""
    if not text:
        return ""
    # Convert Devanagari digits to ASCII digits
    normalized = text.translate(_DEVANAGARI_DIGITS)
    # Decompose so precomposed nukta chars (e.g. ज़ U+095B) split into base + U+093C, strip nukta, recompose
    normalized = unicodedata.normalize("NFD", normalized).replace("\u093c", "")
    normalized = unicodedata.normalize("NFC", normalized)
    # Unify हाँ / हां (and हाँजी / हांजी)
    normalized = normalized.replace("हाँ", "हां")

    # Replace multi-word phrases first, then whole single words, padded with spaces
    for phrase, latin in _DEVANAGARI_PHRASE_MAP:
        pat = rf"(?<![\u0900-\u097F]){re.escape(phrase)}(?![\u0900-\u097F])"
        normalized = re.sub(pat, f" {latin} ", normalized)

    for word, latin in _DEVANAGARI_WORD_MAP.items():
        pat = rf"(?<![\u0900-\u097F]){re.escape(word)}(?![\u0900-\u097F])"
        normalized = re.sub(pat, f" {latin} ", normalized)

    return re.sub(r"\s+", " ", normalized).strip()


@dataclass
class NLUResult:
    detected_language: Optional[str] = None
    explicit_language_switch: Optional[str] = None
    is_yes: bool = False
    is_no: bool = False
    is_repeat_request: bool = False
    is_delete_request: bool = False
    is_distress: bool = False
    is_status_intent: bool = False
    is_apply_intent: bool = False
    extracted_slots: dict[str, Any] = field(default_factory=dict)
    contradictions: list[dict[str, Any]] = field(default_factory=list)
    family_phone: Optional[str] = None


_YES_WORDS = {
    "haan", "han", "ha", "ji", "haanji", "yes", "yeah", "yep", "yup", "ok", "okay",
    "theek", "thik", "sahi", "ho", "hoy", "aam", "aama", "sari", "bilkul", "hai", "chhe",
}
_NO_WORDS = {
    "nahi", "nahin", "na", "no", "nope", "mat", "koni", "illai", "illa", "nahi hai", "nai",
}

_DISTRESS_PATTERNS = [
    r"\b(khana nahi|bhookh|bhukh|no food|starving|bhukhe)\b",
    r"\b(maarpeet|marpeet|pitai|maarta hai|violence|abuse|domestic violence|dhokha|khatra)\b",
    r"\b(suicide|marna chahti|marna chahta|aatmahatya|jaankhatre)\b",
]

_DELETE_PATTERNS = [
    r"\b(mera data delete|data delete|delete my data|data hatao|mera record hatao|forget me)\b",
]

_REPEAT_PATTERNS = [
    r"\b(dobara bolo|phir se|fir se|repeat|dheere bolo|samajh nahi|ek baar aur|pardon|slower)\b",
]

_STATUS_PATTERNS = [
    r"\b(status|haal|aavedan ka status|check status|namanzoor|ruka|atka|paisa nahi aaya)\b",
]

_KOTA_BLOCKS = {
    "ladpura": "ladpura",
    "sangod": "sangod",
    "kaithoon": "kaithoon",
    "ramganj": "ramganjmandi",
    "ramganj mandi": "ramganjmandi",
}
_JAIPUR_BLOCKS = {
    "sanganer": "sanganer",
    "bassi": "bassi",
    "amer": "amer",
}


def _has_any_pattern(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text, flags=re.IGNORECASE) for p in patterns)


def parse_utterance(
    text: str,
    current_slots: CallerSlots,
    awaiting_field: Optional[str] = None,
) -> NLUResult:
    """Extract canonical fields, intents, and contradictions from Hindi/Hadoti/Marwari/English/Marathi/Tamil speech."""
    res = NLUResult()
    raw = normalize_devanagari(text or "").strip()
    low = raw.lower()
    tokens = set(re.findall(r"[a-z]+", low))

    if not raw:
        return res

    # 1. Safety & meta intents first
    res.is_distress = _has_any_pattern(low, _DISTRESS_PATTERNS)
    res.is_delete_request = _has_any_pattern(low, _DELETE_PATTERNS)
    res.is_repeat_request = _has_any_pattern(low, _REPEAT_PATTERNS)
    res.is_status_intent = _has_any_pattern(low, _STATUS_PATTERNS)

    # 2. Language detection / explicit switch
    lang_keywords = [
        ("hadoti", [r"\b(hadoti|marwari|rajasthani|mhare|tharo|koni|chhe|ghano|ram ram)\b"]),
        ("ta", [r"\b(tamil|vanakkam|kanavar|vinnappa|aam|illai|uthavi)\b"]),
        ("mr", [r"\b(marathi|namaskar|majhe|tumhi|kagadpatre|arja|warle)\b"]),
        ("en", [r"\b(english|angrezi|please|widow|pension|farmer|status|check)\b"]),
        ("hi", [r"\b(hindi|namaste|mere|pati|saal|madad|yojana|kagaz)\b"]),
    ]
    explicit_switch_cue = bool(re.search(r"\b(mein bolo|me bolo|speak|language|bhasha|mein baat|in )\b", low)) or len(tokens) <= 3
    for code, pats in lang_keywords:
        if _has_any_pattern(low, pats):
            res.detected_language = code
            if explicit_switch_cue and re.search(r"\b(hindi|hadoti|marwari|rajasthani|english|angrezi|marathi|tamil)\b", low):
                res.explicit_language_switch = code
            break

    # 3. Yes / No detection
    if tokens & _NO_WORDS or re.search(r"\b(nahi hai|not yet|nhi)\b", low):
        res.is_no = True
    if (tokens & _YES_WORDS) and not res.is_no:
        res.is_yes = True

    extracted: dict[str, Any] = {}

    # 4. Marital status & implicit gender
    if re.search(r"\b(pati guzar|pati nahi rahe|pati mar\w*|pati warle|kanavar iranthu\w*|vidhwa|widow|ekal nari)\b", low):
        extracted["marital_status"] = "widowed"
        extracted["gender"] = "female"
    elif re.search(r"\b(talak|divorced|chhod diya|abandoned)\b", low):
        extracted["marital_status"] = "divorced"
        extracted["gender"] = "female"
    elif re.search(r"\b(shadishuda|married|patni|biwi)\b", low):
        extracted["marital_status"] = "married"
    elif re.search(r"\b(avivahit|unmarried|single)\b", low):
        extracted["marital_status"] = "single"

    # Explicit gender hints
    if re.search(r"\b(mahila|aurat|woman|female|maa|mata|behen|ki hoon|chahti|rehti)\b", low):
        extracted.setdefault("gender", "female")
    elif re.search(r"\b(purush|aadmi|man|male|pita|pitaji|father|ka hoon|chahta|rehta)\b", low):
        extracted.setdefault("gender", "male")

    # 5. Age extraction ("62 saal", "62 baras", "age 68", "vay 65", or bare number when awaiting age)
    age_match = re.search(r"\b(\d{2})\s*(?:saal|sal|baras|varsh|years|yr|yrs|vay)\b", low)
    if not age_match:
        age_match = re.search(r"\b(?:age|umra|umar|vay)\s*(?:is|hai|chhe)?\s*(\d{2})\b", low)
    if not age_match and awaiting_field == "age":
        bare = re.search(r"\b(\d{2})\b", low)
        if bare:
            age_match = bare
    if age_match:
        age_val = int(age_match.group(1))
        if 15 <= age_val <= 110:
            extracted["age"] = age_val

    # 6. District & block
    if "kota" in low:
        extracted["district"] = "kota"
        extracted["state"] = "rajasthan"
    elif "jaipur" in low:
        extracted["district"] = "jaipur"
        extracted["state"] = "rajasthan"

    for k, block in _KOTA_BLOCKS.items():
        if k in low:
            extracted["district"] = "kota"
            extracted["block"] = block
            extracted["state"] = "rajasthan"
    for k, block in _JAIPUR_BLOCKS.items():
        if k in low:
            extracted["district"] = "jaipur"
            extracted["block"] = block
            extracted["state"] = "rajasthan"

    # 7. Occupation & disability & children
    if re.search(r"\b(kisan|kheti|farmer|fasal|crop|bigha|hectare|khet)\b", low):
        extracted["occupation"] = "farmer"
    elif re.search(r"\b(mazdoor|majdoor|daily wage|dihadi|labour|shramik)\b", low):
        extracted["occupation"] = "daily_wage"

    if re.search(r"\b(divyang|viklang|handicap|disabled|disability|udid|apahij)\b", low):
        extracted["has_disability"] = True
    if re.search(r"\b(bacch[ae]|children|child|beta|beti|school jaate|palanhar)\b", low):
        extracted["has_dependent_children"] = True

    # 8. Land extraction
    bigha_match = re.search(r"(\d+(?:\.\d+)?)\s*bigha", low)
    hectare_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hectares?|hektares?|ha|acres?)\b", low)
    if bigha_match:
        extracted["land_hectares"] = round(float(bigha_match.group(1)) * 0.25, 2)
    elif hectare_match:
        val = float(hectare_match.group(1))
        if "acre" in hectare_match.group(0):
            val = round(val * 0.405, 2)
        extracted["land_hectares"] = val
    elif re.search(r"\b(zameen nahi|koi zameen nahi|no land|landless|bhoomiheen)\b", low):
        extracted["land_hectares"] = 0.0
    elif awaiting_field == "land_hectares" and res.is_no:
        extracted["land_hectares"] = 0.0

    # 9. Annual income extraction
    lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lac)", low)
    hazar_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hazar|hazaar|thousand|k)\b", low)
    monthly_match = re.search(r"(\d{3,5})\s*(?:mahina|maheena|per month|monthly|/month)", low)
    if lakh_match:
        extracted["annual_income"] = int(float(lakh_match.group(1)) * 100000)
    elif monthly_match:
        extracted["annual_income"] = int(monthly_match.group(1)) * 12
    elif hazar_match:
        val = int(float(hazar_match.group(1)) * 1000)
        extracted["annual_income"] = val * 12 if "mahina" in low or "month" in low else val
    elif re.search(r"\b(paisa nahi|paisa koni|koi kamai nahi|koi aay nahi|garib|bpl|no income|zero income|bahut kam)\b", low):
        extracted["annual_income"] = 24000
    elif awaiting_field == "annual_income":
        num = re.search(r"\b(\d{4,6})\b", low)
        if num:
            extracted["annual_income"] = int(num.group(1))

    # 10. Bank account & existing pension
    if re.search(r"\b(bank khata hai|bank account hai|passbook hai|have a bank|bank hai)\b", low):
        extracted["has_bank_account"] = True
    elif re.search(r"\b(bank khata nahi|no bank|bank account nahi|khata nahi)\b", low):
        extracted["has_bank_account"] = False
    elif awaiting_field == "has_bank_account":
        if res.is_yes:
            extracted["has_bank_account"] = True
        elif res.is_no:
            extracted["has_bank_account"] = False

    if re.search(r"\b(abhi pension milti hai|already get pension|pension aa rahi hai)\b", low):
        extracted["existing_pension"] = True
    elif re.search(r"\b(koi pension nahi|no pension|pension nahi milti|abhi koi pension nahi)\b", low):
        extracted["existing_pension"] = False
    elif awaiting_field == "existing_pension":
        if res.is_yes:
            extracted["existing_pension"] = True
        elif res.is_no:
            extracted["existing_pension"] = False

    # 11. Application number (6-10 digits, avoiding 10-digit Indian mobile numbers when awaiting phone)
    compact_digits_text = re.sub(r"(?<=\d)[\s-]+(?=\d)", "", raw)
    digits_only = re.findall(r"\b(\d{6,10})\b", compact_digits_text)
    if awaiting_field == "family_phone":
        phone_m = re.search(r"\b([6-9]\d{9})\b", re.sub(r"[\s-]", "", raw))
        if phone_m:
            res.family_phone = phone_m.group(1)
    else:
        for d in digits_only:
            if len(d) == 8 or res.is_status_intent or awaiting_field == "application_number":
                extracted["application_number"] = d
                break

    # 12. Contradiction detection (never silently overwrite key facts like age or district)
    current_dict = current_slots.model_dump()
    for field_name in ("age", "district", "marital_status", "annual_income"):
        if field_name in extracted and current_dict.get(field_name) is not None:
            old_val = current_dict[field_name]
            new_val = extracted[field_name]
            if old_val != new_val:
                res.contradictions.append(
                    {"field": field_name, "old_value": old_val, "new_value": new_val}
                )
                del extracted[field_name]

    res.extracted_slots = extracted
    return res
