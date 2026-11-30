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

export class BrowserSpeech {
  constructor() {
    this.ttsEnabled = true;
    this.SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  }

  get sttSupported() {
    return Boolean(this.SpeechRecognition);
  }

  speak(text, lang = "hi", slow = false) {
    if (!this.ttsEnabled || !("speechSynthesis" in window) || !text) return;
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = TTS_LANG_TO_BCP47[lang] || "en-IN";
      utter.rate = slow ? 0.78 : 0.92; // Patient neighbour pacing
      window.speechSynthesis.speak(utter);
    } catch (_) {
      // Ignore TTS errors in headless or muted browsers
    }
  }

  listen(lang = "hi", onResult, onError, onEnd = null) {
    if (!this.SpeechRecognition) {
      onError("Browser SpeechRecognition unavailable — please type or use Keypad.");
      if (onEnd) onEnd(false);
      return null;
    }
    const rec = new this.SpeechRecognition();
    rec.lang = STT_LANG_TO_BCP47[lang] || "hi-IN";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    let settled = false;

    rec.onresult = (event) => {
      settled = true;
      const alt = event.results[0][0];
      onResult(alt.transcript, Number((alt.confidence || 0.9).toFixed(2)));
    };
    rec.onerror = (event) => {
      settled = true;
      onError(`Mic error: ${event.error}`);
    };
    rec.onend = () => {
      if (onEnd) onEnd(settled);
    };

    try {
      rec.start();
    } catch (err) {
      settled = true;
      onError(`Mic start error: ${err?.message || err}`);
      if (onEnd) onEnd(false);
      return null;
    }
    return rec;
  }
}
