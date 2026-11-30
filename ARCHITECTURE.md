# System Architecture & Prototype Tradeoffs

## 1. Architectural Invariants (Non-Negotiable)

1. **Deterministic Eligibility Only:** All scheme matching runs in `backend/engine/eligibility.py` against declarative YAML rules (`data/schemes/*.yaml`). An LLM never decides eligibility, never invents rupee amounts (benefit summaries direct callers to the official portal / e-Mitra / 181 for exact amounts), and untrusted caller speech can never mutate rules or tool permissions.
2. **Privacy by Construction (DPDP Act 2023):**
   - Phone numbers are irreversibly hashed with a salted SHA-256 digest (`security/pii.py`).
   - Sensitive 12-digit IDs, OTPs, PINs, and bank account numbers are scrubbed *before* session state storage or logging.
   - Zero audio recordings stored. Zero database persistence unless `consent_given == True`. Immediate erasure via *"mera data delete karo"*.
3. **Graceful Degradation (Never a Dead Line):**
   - Speech/AI outage → scripted DTMF keypad menu (`1 Hindi, 2 English, 3 Status, 9 Helpline`).
   - Silence/noise → slow repeat → DTMF menu → scheduled human helpline callback (9 AM–9 PM IST).
   - Low ASR confidence (`< 0.60`) → repeat-back confirmation → dialect fallback (`hadoti → hi`, `ta → en → hi`).
4. **Data-Driven Extensibility:**
   - Adding a new state or scheme = adding one YAML file in `data/schemes/` (validated by CI).
   - Adding a new language/dialect = adding one YAML file in `data/i18n/`.

---

## 2. Prototype vs. Finale Tradeoff Decisions

| Dimension | Round 2 Prototype Decision | Why This Tradeoff Wins Round 2 | Finale Production Upgrade |
| :--- | :--- | :--- | :--- |
| **Container Footprint** | Single container (`FastAPI` serving API + static UI on `:3000`) | Zero multi-container startup races, zero CORS issues, boots in <10s on any evaluator machine with `docker compose up`. | Separate autoscaling FastAPI workers + Nginx/CDN + managed Postgres & Redis. |
| **Frontend Stack** | Zero-CDN modular ES6 SPA + Web Speech API | Works 100% offline, zero `npm ci` build failure risk inside Docker, instant load, native mic/TTS support. | React + TypeScript operator/kiosk dashboard alongside SIP telephony bridge. |
| **Session & Consent Storage** | In-memory 30-min TTL store + local SQLite consent DB | Zero external DB credentials required; identical clean repository interface (`SessionStore`, `ConsentStore`). | Swap implementations to Redis (30-min TTL) + encrypted PostgreSQL (90-day retention). |
| **NLU & Speech** | Deterministic multilingual/dialect NLU + Browser Web Speech | Satisfies strict zero-API-key startup rule with sub-100ms local latency and zero per-call API cost during judging. | Enable Sarvam/Bhashini ASR+TTS adapters + Claude Haiku extraction / Sonnet explanation via `.env`. |
| **Telephony & Status** | Browser Phone Simulator + seeded mock applications/SMS | Demonstrates full 8-stage flow (missed call, DTMF, drop/resume, SMS, 7-day callback, rejection recovery) without telecom KYC delays. | Exotel/Twilio SIP webhooks + state portal API/RPA status connectors where authorized. |

---

## 3. Dependency Risk & Outage Resilience Matrix

| External Dependency | Risk if Expensive or Down | Architectural Mitigation |
| :--- | :--- | :--- |
| **LLM (Claude API)** | Rate limits, latency spikes, or cost creep | Small model for extraction, larger only for explanations, 4,000-token & 6-min caps, and full fallback to deterministic local NLU + YAML rules. |
| **Voice ASR/TTS (Sarvam / Bhashini)** | Outage or rising per-minute costs | Swappable `SpeechAdapterRegistry`, cached static audio for common greetings/prompts (~40% TTS reduction), automatic fallback to DTMF keypad menu. |
| **Telephony (Exotel / Twilio)** | Regional carrier congestion | Stateless webhook handlers, queued retryable SMS/callbacks constrained to 9 AM–9 PM IST, missed-call callback pattern lowers toll-free hold times. |
| **Scheme Rules Freshness** | State rules change silently | Every YAML file enforces `source_url` + `last_verified` in CI; rules older than 90 days automatically emit a staleness disclaimer and refer to e-Mitra/181. |
