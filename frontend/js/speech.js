/** Browser Web Speech API wrapper (STT + slow-paced TTS) with zero external API dependencies. */

const LANG_TO_BCP47 = {
  hi: "hi-IN",
  hadoti: "hi-IN",
  en: "en-IN",
  mr: "mr-IN",
  ta: "ta-IN",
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
      utter.lang = LANG_TO_BCP47[lang] || "hi-IN";
      utter.rate = slow ? 0.78 : 0.92; // Patient neighbour pacing
      window.speechSynthesis.speak(utter);
    } catch (_) {
      // Ignore TTS errors in headless or muted browsers
    }
  }

  listen(lang = "hi", onResult, onError) {
    if (!this.SpeechRecognition) {
      onError("Browser SpeechRecognition unavailable — please type or use Keypad.");
      return null;
    }
    const rec = new this.SpeechRecognition();
    rec.lang = LANG_TO_BCP47[lang] || "hi-IN";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (event) => {
      const alt = event.results[0][0];
      onResult(alt.transcript, Number((alt.confidence || 0.9).toFixed(2)));
    };
    rec.onerror = (event) => onError(`Mic error: ${event.error}`);
    rec.start();
    return rec;
  }
}
