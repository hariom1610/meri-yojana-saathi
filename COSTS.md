# Unit Economics & Cost Per Call (`COSTS.md`)

> **Note:** The production table below is a **Finale plan / projection** (not current prototype behaviour). In this prototype, **audio caching, Claude Haiku/Sonnet API calls, SIP telephony, and DLT SMS gateways are NOT implemented/wired**; the prototype runs 100% locally at **₹0.00**.

Target guardrail from pilot impact model: **< ₹100 per completed application** (and **< ₹15–₹22 per 5-minute completed voice call**).

## Finale Plan / Projection: Estimated Production Cost Breakdown (5-Minute Voice Call)

| Cost Component | Finale Plan / Projection Provider | Planned Optimization | Projected Cost / 5-Min Call (INR) |
| :--- | :--- | :--- | :--- |
| **Toll-Free Telephony (Finale plan / projection)** | Exotel / Twilio SIP telephony (not wired in prototype) | Missed-call callback + 6-min hard call cap | ₹4.50 – ₹6.00 |
| **Indian ASR (Speech-to-Text) (Finale plan / projection)** | Sarvam / Bhashini (not wired in prototype) | Turn-level VAD; silence triggers keypad fallback | ₹2.50 – ₹4.00 |
| **Indian TTS (Text-to-Speech) (Finale plan / projection)** | Sarvam / Bhashini (not wired in prototype) | **Audio caching** for static voice phrases (~45% of turns projected) | ₹1.50 – ₹2.50 |
| **LLM Extraction & Phrasing (Finale plan / projection)** | Claude Haiku (extract) + Sonnet (complex explain only; not wired in prototype) | Deterministic YAML rules + 4,000-token hard cap | ₹0.80 – ₹1.80 |
| **Transactional SMS (Finale plan / projection)** | DLT-registered Indian SMS (1–2 SMS; local mock inbox in prototype) | Concise single-checklist summary to family member | ₹0.30 – ₹0.50 |
| **Compute & Storage (Finale plan / projection)** | Stateless containers + Redis + Postgres (in-memory + SQLite in prototype) | 30-min session expiry, zero audio storage | ₹0.25 – ₹0.40 |
| **Projected Total per Completed Call** | | | **₹9.85 – ₹15.20** |

## Finale Plan / Projection: Cost Per Completed Application

Assuming a conservative **30% application conversion rate** from eligible callers (roughly 3.3 eligible calls + 1 follow-up callback per submitted application):

- **4.3 calls × ₹14.00 average = ~₹60.20 per completed application** (projected), leaving ~40% headroom below our **₹100/application** guardrail even with human helpline escalations (~15–20% of calls).

## Current Prototype Cost (Round 2 Judging)

- **₹0.00** — runs 100% locally via deterministic YAML rules, local NLU, SQLite, and Browser Web Speech API with zero external API keys required.
