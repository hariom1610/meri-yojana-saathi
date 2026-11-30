"""Swappable Indian Speech Adapter interface (Sarvam / Bhashini / Browser Web Speech fallback)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SpeechProbeResult:
    ok: bool
    provider: str
    mode: str
    message: str


class SpeechAdapterRegistry:
    def __init__(self, sarvam_key: str = "", bhashini_key: str = ""):
        self.sarvam_key = sarvam_key
        self.bhashini_key = bhashini_key

    def test_provider(self, provider: str) -> SpeechProbeResult:
        if provider == "sarvam_speech":
            if not self.sarvam_key:
                return SpeechProbeResult(
                    ok=False,
                    provider="sarvam",
                    mode="key_not_set",
                    message="SARVAM_API_KEY key not set — Browser Web Speech API + dialect normalizer active.",
                )
            return SpeechProbeResult(
                ok=True,
                provider="sarvam",
                mode="key detected - live integration not wired in this prototype (planned for finale)",
                message="SARVAM_API_KEY key detected - live integration not wired in this prototype (planned for finale).",
            )
        if provider == "bhashini_speech":
            if not self.bhashini_key:
                return SpeechProbeResult(
                    ok=False,
                    provider="bhashini",
                    mode="key_not_set",
                    message="BHASHINI_API_KEY key not set — Browser Web Speech API + dialect normalizer active.",
                )
            return SpeechProbeResult(
                ok=True,
                provider="bhashini",
                mode="key detected - live integration not wired in this prototype (planned for finale)",
                message="BHASHINI_API_KEY key detected - live integration not wired in this prototype (planned for finale).",
            )
        return SpeechProbeResult(
            ok=True,
            provider="browser_web_speech",
            mode="local",
            message="Browser Web Speech API ready.",
        )

    @staticmethod
    def resolve_fallback_language(lang: str) -> str:
        """Dialect -> nearest major language -> Hindi fallback hierarchy."""
        fallback_map = {
            "hadoti": "hi",
            "marwari": "hi",
            "mr": "hi",
            "ta": "en",
            "en": "hi",
            "hi": "hi",
        }
        return fallback_map.get(lang, "hi")
