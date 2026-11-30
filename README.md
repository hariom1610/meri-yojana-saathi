# Meri Yojana Saathi

**One toll-free phone call that finds the government help rural Indians may qualify for—checks their papers, prepares their e-Mitra visit, and follows up after rejection.**

Built for **Scaler × Wispr Flow Hackathon (Round 2 Prototype)**.

---

## One-Command Quickstart (Zero API Keys Required)

```bash
docker compose up --build
```

Open **`http://localhost:3000`** in your browser.

- **No `.env` file needed.** The app boots directly into local deterministic mode and renders the complete **Browser Phone Simulator**.
- Optional external connectors (`ANTHROPIC_API_KEY`, `SARVAM_API_KEY`, `BHASHINI_API_KEY`, `EXOTEL_API_KEY`) are documented in `.env.example` and cleanly report **`key not set`** with deterministic fallbacks when tested without keys.

### Run Locally Without Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn backend.main:app --host 0.0.0.0 --port 3000
```

### Run Automated Test Suite (CI Gate + 120 Scheme Tests + 10 Persona Journeys)

```bash
pytest tests/ -v
```

---

## 3-Minute Demo Walkthrough

1. **0:00–0:35 — Zero-Key Boot & The Kota Widow Call:** Open `http://localhost:3000`, click **1. Kota Widow (62, Hindi/Hadoti)** (or dial manually via Mic/Text). Watch the bot greet respectfully (*"Sarkari yojana ke liye koi paisa nahi lagta"*), obtain consent, ask one short question at a time, and match **Rajasthan Ekal Nari (Vidhwa) Pension** without ever promising approval.
2. **0:35–1:20 — Document Verification, Mismatch Guard & Kiosk/SMS:** Watch interactive *haan/nahi* paper checking flag the missing Husband's Death Certificate, tell her to obtain it from the Gram Panchayat Secretary (Pehchan Portal), warn about **Aadhaar/Jan Aadhaar name-spelling mismatches**, assign the nearest **Ladpura, Kota e-Mitra**, send a simulated SMS checklist to her family member, and schedule a 7-day callback (9 AM–9 PM IST).
3. **1:20–2:10 — Rejection Recovery & Shared-Phone Privacy:** Click **3. Rejected Application (`20260042`)**. The bot verifies she is alone on a shared family phone, reads the `NAME_MISMATCH` rejection in plain Hindi, builds a corrected checklist, SMSes it, and provides both e-Mitra and **CPGRAMS / 181** grievance escalation.
4. **2:10–3:00 — Real-World Rural Edge Cases:** Demo **Distress (181/112 override)**, **Low ASR Confidence (<0.6 repeat-back)**, **Simulate AI Outage → DTMF Keypad Menu**, **Anonymous Mode (zero DB save)**, **DPDP Delete Data**, and clicking **Test** on external connectors to confirm clean `key not set` behavior.

---

## Repository Structure

Every file owns one clear responsibility:

- `data/schemes/*.yaml` — 6 Rajasthan & Central scheme prototype rules (illustrative, confirm with the department; deterministic YAML; CI fails if `source_url` is missing).
- `data/i18n/*.yaml` — Swappable language packs (`hi`, `hadoti`, `en`, `mr`, `ta`). New language = one YAML file.
- `data/kiosks_rajasthan.yaml`, `data/rejection_reasons.yaml`, `data/mock_applications.yaml` — Seeded Kota/Jaipur kiosks and rejection recovery mappings.
- `backend/engine/` — Pure deterministic eligibility evaluator (`eligibility.py`), strict YAML loader (`rule_loader.py`), multilingual dialect NLU (`nlu.py`), 8-stage state machine (`dialogue.py`), checklist/kiosk/status modules.
- `backend/security/` — DPDP Act 2023 PII/ID/OTP scrubber, salted SHA-256 phone hashing, prompt-injection guard, 5 calls/day & 6-min/4,000-token caps.
- `backend/storage/` — 30-min TTL session store (Redis-ready interface) + consent-only SQLite store (90-day TTL, right to erasure).
- `backend/adapters/` — Swappable Claude LLM, Sarvam/Bhashini Speech, and Exotel Telephony interfaces with zero-key fallbacks.
- `frontend/` — Offline-ready, zero-CDN Browser Phone Simulator with Web Speech API mic/TTS, DTMF keypad, live checklist, and telemetry.
- `tests/` — Strict YAML CI check, 120 scheme matrix tests (20 per scheme), security/privacy tests, edge-case tests, and 10 end-to-end persona tests.

---

## Known limitations

- **Illustrative prototype scheme rules & sample kiosks:** The 6 YAML scheme files (`data/schemes/*.yaml`) and Rajasthan e-Mitra kiosks (`data/kiosks_rajasthan.yaml`) are prototype/sample datasets; always confirm current slabs and eligibility with the concerned department, e-Mitra, or helpline **181**.
- **Mocked government status & SMS:** Rajasthan SSP/e-Mitra portals do not offer open public status APIs, so application lookups (`20260042`, `20260099`, `20260108`, `20260205`) and SMS delivery run locally in the prototype.
- **Browser Web Speech vs. production dialect ASR:** Browser STT works well for Hindi/English demos without API keys (with Devanagari normalization), while noisy rural Hadoti/Marwari telephony requires live regional ASR/TTS wiring.
- **No approval authority:** Meri Yojana Saathi prepares accurate applications and guides grievance recovery; final eligibility and disbursement always remain with the concerned government department.

---

## Prototype vs finale

| Capability | Current Prototype (Round 2) | Finale Plan / Projection |
| :--- | :--- | :--- |
| **Speech (ASR / TTS)** | Browser Web Speech API (`hi-IN` STT, `en-IN` TTS) + Devanagari & dialect normalizer | Sarvam / Bhashini regional ASR & TTS with cached static audio prompts |
| **NLU & Phrasing** | 100% local deterministic NLU + YAML rules (zero external LLM calls) | Claude Haiku (slot extraction) + Sonnet (complex phrasing); eligibility remains deterministic YAML |
| **Telephony & SMS** | Browser Phone Simulator + local mock SMS inbox & 9 AM–9 PM callback scheduler | Exotel / Twilio SIP toll-free telephony & DLT SMS gateway |
| **Storage & Status** | In-memory 30-min session store + SQLite consent DB + mock application statuses | Redis session store + encrypted PostgreSQL + authorized state portal status connectors |
