"""Smoke tests for Phase 3 voice-first frontend structure and speech wrapper."""

from __future__ import annotations

import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_index_html_preserves_all_js_ids_and_voice_first_controls():
    html = (REPO_ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    app_js = (REPO_ROOT / "frontend" / "js" / "app.js").read_text(encoding="utf-8")
    sim_js = (REPO_ROOT / "frontend" / "js" / "simulator.js").read_text(encoding="utf-8")

    referenced_ids = set(re.findall(r'getElementById\(["\']([^"\']+)["\']\)', app_js + sim_js))
    # Also include IDs referenced in setCallControlsEnabled array
    referenced_ids.update([
        "utterance-input", "btn-send", "btn-drop-call",
        "btn-silence", "btn-repeat", "btn-delete-data", "btn-mic",
    ])
    for elem_id in referenced_ids:
        assert f'id="{elem_id}"' in html, f"Missing element id={elem_id} in frontend/index.html"

    # Inline SVG favicon present
    assert 'rel="icon"' in html and "data:image/svg+xml" in html
    # Edge-case controls collapsed by default
    assert '<details class="edge-box">' in html
    assert '<details class="edge-box" open>' not in html
    # Tap to talk + 7 personas present
    assert "Tap to talk" in html
    assert html.count("class=\"persona-btn\"") == 7


def test_speech_js_has_onend_and_expected_stt_tts_locales():
    speech_js = (REPO_ROOT / "frontend" / "js" / "speech.js").read_text(encoding="utf-8")
    assert "rec.onend" in speech_js
    assert 'hi: "hi-IN"' in speech_js
    assert 'hadoti: "hi-IN"' in speech_js
    assert 'hi: "en-IN"' in speech_js
    assert 'hadoti: "en-IN"' in speech_js
    assert 'mr: "en-IN"' in speech_js
    assert 'ta: "en-IN"' in speech_js
