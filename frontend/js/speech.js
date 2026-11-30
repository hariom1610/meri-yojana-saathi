/** Browser Web Speech API wrapper (STT + slow-paced TTS) with zero external API dependencies. */

const STT_LANG_TO_BCP47 = {
  hi: "hi-IN",
  hadoti: "hi-IN",
  en: "en-IN",
  mr: "mr-IN",
  ta: "ta-IN",
};

// Romanized (Latin-script) Hindi/regional replies sound clearer with an Indian-English voice.
const TTS_LANG_TO_BCP47 = {
  hi: "en-IN",
  hadoti: "en-IN",
  en: "en-IN",
  mr: "en-IN",
  ta: "en-IN",
};

export function sanitizeForSpeech(text) {
  if (!text) return "";
  return String(text)
    .replace(/^(?:Kagaz|Document)\s*\d+\/\d+:\s*/i, "")
    .replace(/\b(?:Kagaz|Document)\s*\d+\/\d+:\s*/gi, "")
    .replace(/\bPaper\s*\d+\s*of\s*\d+:\s*/gi, "")
    .replace(/https?:\/\/\S+/gi, "")
    .replace(/\([^)]*\)/g, "")
    .replace(/\bKagaz\b/g, "Kaagaz")
    .replace(/\bkagaz\b/g, "kaagaz")
    .replace(/\s+([,.?!;:])/g, "$1")
    .replace(/\s{2,}/g, " ")
    .trim();
}

export class BrowserSpeech {
  constructor() {
    this.ttsEnabled = true;
    this._speakToken = 0;
    this._activeRec = null;
    this.SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  }

  get voiceEnabled() {
    return this.ttsEnabled;
  }

  set voiceEnabled(val) {
    this.ttsEnabled = Boolean(val);
  }

  get sttSupported() {
    return Boolean(this.SpeechRecognition);
  }

  stopSpeaking() {
    this._speakToken += 1;
    if ("speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch (_) {
        // Ignore TTS cancel errors
      }
    }
  }

  stopListening() {
    if (this._activeRec) {
      try {
        this._activeRec.abort();
      } catch (_) {
        // Ignore abort errors
      }
      this._activeRec = null;
    }
  }

  speak(text, lang = "hi", slow = false, onEnd = null) {
    const spoken = sanitizeForSpeech(text);
    if (!this.ttsEnabled || !("speechSynthesis" in window) || !spoken) return;
    try {
      this._speakToken += 1;
      const myToken = this._speakToken;
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(spoken);
      utter.lang = TTS_LANG_TO_BCP47[lang] || "en-IN";
      utter.rate = slow ? 0.78 : 0.92; // Patient neighbour pacing
      utter.onend = () => {
        if (myToken === this._speakToken && onEnd) onEnd();
      };
      window.speechSynthesis.speak(utter);
    } catch (_) {
      // Ignore TTS errors in headless or muted browsers
    }
  }

  listen(lang = "hi", onResult, onError, onEnd = null, onInterim = null) {
    if (!this.SpeechRecognition) {
      onError(
        "Voice recognition is unsupported in this browser — use Chrome/Edge for mic, or type below / use Keypad.",
        "unsupported"
      );
      if (onEnd) onEnd(false);
      return null;
    }

    this.stopListening();
    const rec = new this.SpeechRecognition();
    this._activeRec = rec;
    rec.lang = STT_LANG_TO_BCP47[lang] || "hi-IN";
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    let settled = false;

    rec.onresult = (event) => {
      let finalText = "";
      let interimText = "";
      let bestConf = 0.9;
      for (let i = 0; i < event.results.length; i += 1) {
        const res = event.results[i];
        const alt = res[0];
        if (res.isFinal) {
          finalText += `${alt.transcript} `;
          bestConf = Number((alt.confidence || 0.9).toFixed(2));
        } else {
          interimText += `${alt.transcript} `;
        }
      }
      if (interimText.trim() && onInterim) {
        onInterim(interimText.trim());
      }
      if (finalText.trim()) {
        settled = true;
        onResult(finalText.trim(), bestConf);
      }
    };

    rec.onerror = (event) => {
      settled = true;
      const code = event.error || "unknown";
      let msg = `Mic error: ${code}. You can type your reply below.`;
      if (code === "not-allowed" || code === "service-not-allowed") {
        msg = "Microphone permission denied — allow mic access in your browser address bar, or type below.";
      } else if (code === "audio-capture") {
        msg = "No microphone detected — check your mic connection or type your reply below.";
      } else if (code === "no-speech") {
        msg = "Aawaz nahi aayi / No speech detected — tap 'Tap to talk' to speak again, or type below.";
      }
      onError(msg, code);
    };

    rec.onend = () => {
      if (this._activeRec === rec) this._activeRec = null;
      if (onEnd) onEnd(settled);
    };

    try {
      rec.start();
    } catch (err) {
      settled = true;
      this._activeRec = null;
      onError(`Mic start error: ${err?.message || err}`, "start-failed");
      if (onEnd) onEnd(false);
      return null;
    }
    return rec;
  }
}
