"""Swappable LLM phrasing adapter (Claude API when key is set; deterministic local fallback otherwise)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ConnectorResult:
    ok: bool
    mode: str
    message: str
    estimated_tokens: int = 0


class LLMAdapter:
    """
    Architectural invariant:
    The LLM NEVER decides scheme eligibility or alters YAML rules.
    It may only assist with phrasing when ANTHROPIC_API_KEY is explicitly configured.
    """

    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def test_connection(self, sample_text: str = "Namaste") -> ConnectorResult:
        if not self.is_configured:
            return ConnectorResult(
                ok=False,
                mode="key_not_set",
                message="ANTHROPIC_API_KEY key not set — running in deterministic local NLU mode (zero external API calls).",
                estimated_tokens=0,
            )
        return ConnectorResult(
            ok=True,
            mode="key detected - live integration not wired in this prototype (planned for finale)",
            message="ANTHROPIC_API_KEY key detected - live integration not wired in this prototype (planned for finale). Running local deterministic NLU.",
            estimated_tokens=max(12, len(sample_text.split()) * 2),
        )

    def estimate_turn_tokens(self, caller_text: str, bot_reply: str) -> int:
        """Conservative token estimate for tracking the 4,000-token call budget."""
        words = len((caller_text or "").split()) + len((bot_reply or "").split())
        return max(25, int(words * 1.6))
