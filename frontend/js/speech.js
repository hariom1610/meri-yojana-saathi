/** Browser Web Speech API wrapper (STT + native Indian voice TTS) with zero external API dependencies. */

const STT_LANG_TO_BCP47 = {
  hi: "hi-IN",
  hadoti: "hi-IN",
  en: "en-IN",
  mr: "mr-IN",
  ta: "ta-IN",
};

const TTS_LANG_TO_BCP47 = {
  hi: "hi-IN",
  hadoti: "hi-IN",
  mr: "mr-IN",
  ta: "ta-IN",
  en: "en-IN",
};

const DEVANAGARI_DIGITS = ["०", "१", "२", "३", "४", "५", "६", "७", "८", "९"];

const TTS_PHRASE_TO_DEVANAGARI = [
  ["Meri Yojana Saathi", "मेरी योजना साथी"],
  ["Yojana Saathi", "योजना साथी"],
  ["Sarkari yojana", "सरकारी योजना"],
  ["Mukhyamantri Ekal Nari Samman", "मुख्यमंत्री एकल नारी सम्मान"],
  ["Mukhyamantri Vriddhajan Samman", "मुख्यमंत्री वृद्धजन सम्मान"],
  ["Mukhyamantri Vishesh Yogyajan", "मुख्यमंत्री विशेष योग्यजन"],
  ["Rajasthan Palanhar Yojana", "राजस्थान पालनहार योजना"],
  ["Pradhan Mantri Kisan Samman Nidhi", "प्रधानमंत्री किसान सम्मान निधि"],
  ["Rashtriya Khadya Suraksha", "राष्ट्रीय खाद्य सुरक्षा"],
  ["Vidhwa Pension Yojana", "विधवा पेंशन योजना"],
  ["vidhwa pension", "विधवा पेंशन"],
  ["vriddhavastha pension", "वृद्धावस्था पेंशन"],
  ["divyang pension", "दिव्यांग पेंशन"],
  ["Mrityu Praman Patra", "मृत्यु प्रमाण पत्र"],
  ["Praman Patra", "प्रमाण पत्र"],
  ["Jan Aadhaar Card", "जन आधार कार्ड"],
  ["Jan Aadhaar", "जन आधार"],
  ["Aadhaar Card", "आधार कार्ड"],
  ["Aadhaar", "आधार"],
  ["Bank Passbook", "बैंक पासबुक"],
  ["bank khata", "बैंक खाता"],
  ["Voter ID", "वोटर आईडी"],
  ["Gram Panchayat", "ग्राम पंचायत"],
  ["e-Mitra", "ई-मित्र"],
  ["kya aapke paas", "क्या आपके पास"],
  ["haan ya nahi boliye", "हाँ या नहीं बोलिए"],
  ["haan ya nahi", "हाँ या नहीं"],
  ["haan ya na bolo", "हाँ या ना बोलो"],
  ["main Yojana Saathi hoon", "मैं योजना साथी हूँ"],
  ["note kar liya", "नोट कर लिया"],
  ["kagazat check karein", "कागज़ात चेक करें"],
  ["koi paisa nahi lagta", "कोई पैसा नहीं लगता"],
];

const TTS_WORD_TO_DEVANAGARI = {
  namaste: "नमस्ते",
  ram: "राम",
  sa: "सा",
  main: "मैं",
  hoon: "हूँ",
  hai: "है",
  hain: "हैं",
  ho: "हो",
  aap: "आप",
  aapka: "आपका",
  aapki: "आपकी",
  aapke: "आपके",
  aapko: "आपको",
  aapne: "आपने",
  thari: "थारी",
  tharo: "थारो",
  thare: "थारे",
  hum: "हम",
  maine: "मैंने",
  mujhe: "मुझे",
  mera: "मेरा",
  meri: "मेरी",
  mere: "मेरे",
  ka: "का",
  ki: "की",
  ke: "के",
  ko: "को",
  se: "से",
  mein: "में",
  me: "में",
  par: "पर",
  aur: "और",
  ya: "या",
  toh: "तो",
  hi: "ही",
  bhi: "भी",
  nahi: "नहीं",
  na: "ना",
  koni: "कोनी",
  haan: "हाँ",
  ji: "जी",
  dhanyavaad: "धन्यवाद",
  ghano: "घणो",
  theek: "ठीक",
  badhiya: "बढ़िया",
  kripya: "कृपया",
  chhe: "छे",
  kya: "क्या",
  kai: "काई",
  kaunsi: "कौनसी",
  kitni: "कितनी",
  koi: "कोई",
  kuch: "कुछ",
  sabhi: "सभी",
  bhasha: "भाषा",
  baat: "बात",
  karenge: "करेंगे",
  karunga: "करूँगा",
  karo: "करो",
  kariye: "करिए",
  karein: "करें",
  karega: "करेगा",
  hogi: "होगी",
  batayein: "बताएं",
  bataiye: "बताइए",
  batao: "बताओ",
  bataunga: "बताऊँगा",
  boliye: "बोलिए",
  bolo: "बोलो",
  jaankari: "जानकारी",
  madad: "मदद",
  paristhiti: "परिस्थिति",
  umra: "उम्र",
  saal: "साल",
  baras: "बरस",
  zile: "ज़िले",
  kota: "कोटा",
  jaipur: "जयपुर",
  shadishuda: "शादीशुदा",
  avivahit: "अविवाहित",
  jeevansathi: "जीवनसाथी",
  pati: "पति",
  guzar: "गुज़र",
  gaye: "गए",
  gya: "गया",
  parivar: "परिवार",
  ghar: "घर",
  salana: "सालाना",
  aay: "आय",
  kamai: "कमाई",
  khud: "खुद",
  bank: "बैंक",
  khata: "खाता",
  sarkari: "सरकारी",
  yojana: "योजना",
  yojanaayein: "योजनाएं",
  pension: "पेंशन",
  milti: "मिलती",
  sakti: "सकती",
  sakte: "सकते",
  kheti: "खेती",
  zameen: "ज़मीन",
  mahila: "महिला",
  purush: "पुरुष",
  vidhwa: "विधवा",
  divyang: "दिव्यांग",
  kisan: "किसान",
  list: "लिस्ट",
  phone: "फ़ोन",
  sms: "एसएमएस",
  number: "नंबर",
  aavedak: "आवेदक",
  aavedan: "आवेदन",
  akele: "अकेले",
  otp: "ओटीपी",
  pin: "पिन",
  mat: "मत",
  dijiye: "दीजिए",
  surakshit: "सुरक्षित",
  rahein: "रहें",
  turant: "तुरंत",
  muft: "मुफ़्त",
  call: "कॉल",
  aawaz: "आवाज़",
  saaf: "साफ़",
  dheere: "धीरे",
  dobara: "दोबारा",
  hindi: "हिंदी",
  english: "अंग्रेजी",
  status: "स्टेटस",
  helpline: "हेल्पलाइन",
  najdeeki: "नज़दीकी",
  check: "चेक",
  delete: "डिलीट",
  kagaz: "कागज़",
  kaagaz: "कागज़",
  kagazat: "कागज़ात",
  taiyaar: "तैयार",
  banwane: "बनवाने",
  honge: "होंगे",
  tareeka: "तरीका",
  baad: "बाद",
  ise: "इसे",
  dhyan: "ध्यान",
  dein: "दें",
  naam: "नाम",
  chahiye: "चाहिए",
  patra: "पात्र",
  vibhag: "विभाग",
  faisla: "फ़ैसला",
  pakka: "पक्का",
  liye: "लिए",
  yeh: "यह",
  chahte: "चाहते",
  rehte: "रहते",
  praman: "प्रमाण",
  ab: "अब",
  banwayein: "बनवाएं",
  janm: "जन्म",
  tithi: "तिथि",
  bhawan: "भवन",
  bolein: "बोलें",
  sadasyon: "सदस्यों",
  office: "ऑफिस",
  checklist: "चेकलिस्ट",
};

let cachedVoices = [];

function refreshVoices() {
  if (!("speechSynthesis" in window) || typeof window.speechSynthesis.getVoices !== "function") {
    return [];
  }
  cachedVoices = window.speechSynthesis.getVoices() || [];
  return cachedVoices;
}

if (typeof window !== "undefined" && "speechSynthesis" in window) {
  refreshVoices();
  if (typeof window.speechSynthesis.addEventListener === "function") {
    window.speechSynthesis.addEventListener("voiceschanged", refreshVoices);
  } else {
    window.speechSynthesis.onvoiceschanged = refreshVoices;
  }
}

export function pickVoice(langCode) {
  const voices = cachedVoices.length ? cachedVoices : refreshVoices();
  if (!voices.length) return null;

  const code = String(langCode || "hi-IN");
  if (code === "hi-IN") {
    const hiVoices = voices.filter((v) => String(v.lang || "").toLowerCase().startsWith("hi"));
    return (
      hiVoices.find((v) => /Google हिन्दी|Swara|Madhur|Hemant|hi-IN/i.test(`${v.name} ${v.lang}`)) ||
      hiVoices[0] ||
      voices.find((v) => /hi-IN/i.test(String(v.lang || ""))) ||
      null
    );
  }
  if (code === "mr-IN") {
    const mrVoices = voices.filter((v) => String(v.lang || "").toLowerCase().startsWith("mr"));
    return mrVoices[0] || pickVoice("hi-IN");
  }
  if (code === "ta-IN") {
    const taVoices = voices.filter((v) => String(v.lang || "").toLowerCase().startsWith("ta"));
    return taVoices[0] || pickVoice("en-IN");
  }
  if (code === "en-IN") {
    const enVoices = voices.filter((v) => String(v.lang || "").toLowerCase().startsWith("en"));
    return (
      enVoices.find((v) => /Ravi|Heera|Neerja|Prabhat|Google UK English|en-IN/i.test(`${v.name} ${v.lang}`)) ||
      enVoices.find((v) => /en-IN/i.test(String(v.lang || ""))) ||
      enVoices[0] ||
      null
    );
  }
  return voices.find((v) => String(v.lang || "").toLowerCase() === code.toLowerCase()) || null;
}

export function toDevanagariTTS(text) {
  if (!text) return "";
  let out = String(text);
  for (const [phrase, dev] of TTS_PHRASE_TO_DEVANAGARI) {
    const escaped = phrase.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    out = out.replace(new RegExp(`\\b${escaped}\\b`, "gi"), dev);
  }
  out = out.replace(/\b[A-Za-z]+\b/g, (word) => TTS_WORD_TO_DEVANAGARI[word.toLowerCase()] || word);
  out = out.replace(/[0-9]/g, (d) => DEVANAGARI_DIGITS[Number(d)]);
  return out.replace(/\s{2,}/g, " ").trim();
}

export function sanitizeForSpeech(text, lang = "hi") {
  if (!text) return "";
  let cleaned = String(text)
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

  if (lang === "hi" || lang === "hadoti") {
    cleaned = toDevanagariTTS(cleaned);
  }
  return cleaned;
}

export class BrowserSpeech {
  constructor() {
    this.ttsEnabled = true;
    this._speakToken = 0;
    this._speakFallbackTimer = null;
    this._activeRec = null;
    this._consecutiveNoSpeech = 0;
    this._manuallyStopped = false;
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

  get micActive() {
    return Boolean(this._activeRec);
  }

  stopSpeaking() {
    this._speakToken += 1;
    if (this._speakFallbackTimer) {
      clearTimeout(this._speakFallbackTimer);
      this._speakFallbackTimer = null;
    }
    if ("speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch (_) {
        // Ignore TTS cancel errors
      }
    }
  }

  stopListening() {
    this._manuallyStopped = true;
    if (this._activeRec) {
      try {
        this._activeRec.abort();
      } catch (_) {
        // Ignore abort errors
      }
      this._activeRec = null;
    }
  }

  speak(text, lang = "hi", slowOrOnDone = false, maybeOnDone = null) {
    let slow = false;
    let onDone = maybeOnDone;
    if (typeof slowOrOnDone === "function") {
      onDone = slowOrOnDone;
    } else {
      slow = Boolean(slowOrOnDone);
    }

    const spoken = sanitizeForSpeech(text, lang);
    if (!this.ttsEnabled || !("speechSynthesis" in window) || !spoken) {
      if (onDone) onDone();
      return;
    }

    // Stop listening before speaking so mic never picks up bot TTS audio.
    this.stopListening();
    this.stopSpeaking();

    try {
      const myToken = this._speakToken;
      let doneCalled = false;
      const finish = () => {
        if (doneCalled || myToken !== this._speakToken) return;
        doneCalled = true;
        if (this._speakFallbackTimer) {
          clearTimeout(this._speakFallbackTimer);
          this._speakFallbackTimer = null;
        }
        if (onDone) onDone();
      };

      const targetLang = TTS_LANG_TO_BCP47[lang] || "hi-IN";
      const utter = new SpeechSynthesisUtterance(spoken);
      this._utter = utter; // keep a reference so Chrome does not garbage-collect it before onend fires
      utter.lang = targetLang;
      const chosenVoice = pickVoice(targetLang);
      if (chosenVoice) {
        utter.voice = chosenVoice;
      }
      utter.rate = slow ? 0.78 : 0.93;
      utter.pitch = 1.0;
      utter.onend = finish;
      utter.onerror = finish;

      const fallbackMs = Math.max(4500, Math.min(25000, spoken.length * 100));
      this._speakFallbackTimer = setTimeout(finish, fallbackMs);

      window.speechSynthesis.speak(utter);
    } catch (_) {
      // Ignore TTS errors in headless or muted browsers
    }
  }

  listen(lang = "hi", onResult, onError, onEnd = null, onInterim = null, isRetry = false) {
    if (!this.SpeechRecognition) {
      onError(
        "Voice recognition is unsupported in this browser — use Chrome/Edge for mic, or type below / use Keypad.",
        "unsupported"
      );
      if (onEnd) onEnd(false);
      return null;
    }

    if (!isRetry) {
      this._consecutiveNoSpeech = 0;
    }
    this.stopListening();
    this._manuallyStopped = false;

    const rec = new this.SpeechRecognition();
    this._activeRec = rec;
    rec.lang = STT_LANG_TO_BCP47[lang] || "hi-IN";
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    let settled = false;
    let hadNoSpeech = false;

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
        this._consecutiveNoSpeech = 0;
        settled = true;
        onResult(finalText.trim(), bestConf);
      }
    };

    rec.onerror = (event) => {
      const code = event.error || "unknown";
      if (code === "aborted") return;
      if (code === "no-speech") {
        hadNoSpeech = true;
        this._consecutiveNoSpeech += 1;
        if (this._consecutiveNoSpeech === 1) {
          // Allow 1 automatic retry inside rec.onend before giving up.
          return;
        }
        settled = true;
        onError("Didn't catch that — tap mic or type below", "no-speech");
        return;
      }

      settled = true;
      let msg = `Mic error: ${code}. You can type your reply below.`;
      if (code === "not-allowed" || code === "service-not-allowed") {
        msg = "Microphone permission denied — allow mic access in your browser address bar, or type below.";
      } else if (code === "audio-capture") {
        msg = "No microphone detected — check your mic connection or type your reply below.";
      }
      onError(msg, code);
    };

    rec.onend = () => {
      if (this._activeRec === rec) this._activeRec = null;
      if (!settled && hadNoSpeech && this._consecutiveNoSpeech === 1 && !this._manuallyStopped) {
        if (onInterim) {
          onInterim("Listening again…");
        }
        setTimeout(() => {
          if (!this._manuallyStopped) {
            this.listen(lang, onResult, onError, onEnd, onInterim, true);
          } else if (onEnd) {
            onEnd(false);
          }
        }, 150);
        return;
      }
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
