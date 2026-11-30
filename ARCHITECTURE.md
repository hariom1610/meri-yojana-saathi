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

| Dimension | Current Prototype Behaviour | Why This Tradeoff Wins Round 2 | Finale Plan / Projection (Not Implemented Yet) |
| :--- | :--- | :--- | :--- |
| **Container Footprint** | Single container (`FastAPI` serving API + static UI on `:3000`) | Zero multi-container startup races, zero CORS issues, boots in <10s on any evaluator machine with `docker compose up`. | Finale plan / projection: Separate autoscaling FastAPI workers + Nginx/CDN + managed Postgres & Redis. |
| **Frontend Stack** | Zero-CDN modular ES6 SPA + Web Speech API | Works 100% offline, zero `npm ci` build failure risk inside Docker, instant load, native mic/TTS support. | Finale plan / projection: React + TypeScript operator/kiosk dashboard alongside SIP telephony bridge. |
| **Session & Consent Storage** | In-memory 30-min TTL store + local SQLite consent DB | Zero external DB credentials required; identical clean repository interface (`SessionStore`, `ConsentStore`). | Finale plan / projection: Swap implementations to Redis (30-min TTL) + encrypted PostgreSQL (90-day retention). |
| **NLU & Speech** | Deterministic multilingual/dialect NLU + Browser Web Speech | Satisfies strict zero-API-key startup rule with sub-100ms local latency and zero per-call API cost during judging. | Finale plan / projection: Sarvam/Bhashini ASR+TTS with audio caching + Claude Haiku extraction / Sonnet explanation (not wired in prototype). |
| **Telephony & Status** | Browser Phone Simulator + seeded mock applications/SMS | Demonstrates full 8-stage flow (missed call, DTMF, drop/resume, SMS, 7-day callback, rejection recovery) without telecom KYC delays. | Finale plan / projection: Exotel/Twilio SIP telephony webhooks + real state portal status APIs/RPA where authorized (not wired in prototype). |

---

## 3. Dependency Risk & Outage Resilience Matrix (Finale Plan / Projection vs. Prototype)

| External Dependency | Risk if Expensive or Down | Planned Mitigation (Finale Plan / Projection) & Prototype Status |
| :--- | :--- | :--- |
| **LLM (Claude Haiku / Sonnet — Finale plan / projection)** | Rate limits, latency spikes, or cost creep | **Finale plan / projection:** Haiku for extraction, Sonnet only for explanations, 4,000-token & 6-min caps. **Current prototype:** 100% deterministic local NLU + YAML rules (zero LLM calls). |
| **Voice ASR/TTS (Sarvam / Bhashini — Finale plan / projection)** | Outage or rising per-minute costs | **Finale plan / projection:** Swappable `SpeechAdapterRegistry` + audio caching for common greetings/prompts (~40% TTS reduction projected). **Current prototype:** Browser Web Speech API + DTMF keypad fallback (no server-side audio caching wired). |
| **Telephony (Exotel / Twilio SIP — Finale plan / projection)** | Regional carrier congestion | **Finale plan / projection:** Stateless SIP webhook handlers, queued retryable SMS/callbacks constrained to 9 AM–9 PM IST. **Current prototype:** Local Browser Phone Simulator & local SMS inbox. |
| **Scheme Rules Freshness & Status APIs** | State rules change silently; no open status APIs | **Current prototype:** YAML files enforce `source_url` + `last_verified` in CI; rules >90 days emit a staleness note; mock applications (`data/mock_applications.yaml`). **Finale plan / projection:** Real state portal status APIs where authorized. |
