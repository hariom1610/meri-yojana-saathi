# Unit Economics & Cost Per Call (`COSTS.md`)

Target guardrail from pilot impact model: **< ₹100 per completed application** (and **< ₹15–₹22 per 5-minute completed voice call**).

## Estimated Production Cost Breakdown (5-Minute Voice Call)

| Cost Component | Production Provider | Optimization Applied | Est. Cost / 5-Min Call (INR) |
| :--- | :--- | :--- | :--- |
| **Toll-Free Telephony** | Exotel / Twilio India | Missed-call callback + 6-min hard call cap | ₹4.50 – ₹6.00 |
| **Indian ASR (Speech-to-Text)** | Sarvam / Bhashini | Turn-level VAD; silence triggers keypad fallback | ₹2.50 – ₹4.00 |
| **Indian TTS (Text-to-Speech)** | Sarvam / Bhashini | **Cached static voice phrases** (~45% of turns cached) | ₹1.50 – ₹2.50 |
| **LLM Extraction & Phrasing** | Claude Haiku (extract) + Sonnet (complex explain only) | Deterministic YAML rules + 4,000-token hard cap | ₹0.80 – ₹1.80 |
| **Transactional SMS** | DLT-registered Indian SMS (1–2 SMS) | Concise single-checklist summary to family member | ₹0.30 – ₹0.50 |
| **Compute & Storage** | Stateless containers + Redis + Postgres | 30-min session expiry, zero audio storage | ₹0.25 – ₹0.40 |
| **Total per Completed Call** | | | **₹9.85 – ₹15.20** |

## Cost Per Completed Application

Assuming a conservative **30% application conversion rate** from eligible callers (roughly 3.3 eligible calls + 1 follow-up callback per submitted application):

- **4.3 calls × ₹14.00 average = ~₹60.20 per completed application**, leaving ~40% headroom below our **₹100/application** guardrail even with human helpline escalations (~15–20% of calls).

## Prototype Cost (Round 2 Judging)

- **₹0.00** — runs 100% locally via deterministic YAML rules, local NLU, SQLite, and Browser Web Speech API with zero external API keys required.
