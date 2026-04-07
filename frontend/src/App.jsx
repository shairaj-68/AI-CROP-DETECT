import { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import {
  Activity,
  AlertTriangle,
  Bot,
  CloudRain,
  FileDown,
  Leaf,
  MessagesSquare,
  Mic,
  Moon,
  Sprout,
  Sun,
  Users,
} from "lucide-react";
import {
  createCommunity,
  createGrowth,
  createReport,
  fetchAlerts,
  fetchCommunity,
  fetchEducation,
  fetchGrowth,
  fetchHistory,
  predictDisease,
  requestAdvisory,
  requestChat,
  requestEducationLiveContent,
  requestWeatherRisk,
} from "./services/api";
import HealthGauge from "./components/HealthGauge";

const tabs = [
  { id: "detect", title: "Detect", icon: Leaf },
  { id: "doctor", title: "AI Crop Doctor", icon: Bot },
  { id: "alerts", title: "Alerts", icon: AlertTriangle },
  { id: "voice", title: "Voice Assistant", icon: Mic },
  { id: "growth", title: "Growth Tracker", icon: Activity },
  { id: "community", title: "Community", icon: Users },
  { id: "education", title: "Education", icon: Sprout },
];

const languageMap = {
  en: { label: "English", locale: "en-US", voiceTags: ["en-US", "en-GB"] },
  hi: { label: "Hindi", locale: "hi-IN", voiceTags: ["hi-IN", "hi"] },
  ta: { label: "Tamil", locale: "ta-IN", voiceTags: ["ta-IN", "ta"] },
};

function getSpeechSynthesis() {
  return globalThis.speechSynthesis || null;
}

function getSpeechRecognitionCtor() {
  return globalThis.SpeechRecognition || globalThis.webkitSpeechRecognition || null;
}

function findPreferredVoice(voices, profile) {
  for (const voice of voices) {
    const voiceLanguage = (voice.lang || "").toLowerCase();
    for (const tag of profile.voiceTags) {
      if (voiceLanguage.startsWith(tag.toLowerCase())) {
        return voice;
      }
    }
  }

  return null;
}

function getEducationBadgeLabel(topic) {
  if (topic.media_type === "short-video") {
    return "Video";
  }
  if (topic.media_type === "image-guide") {
    return "Image Guide";
  }
  return "Infographic";
}

function getFallbackMediaDataUrl(label = "Media") {
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='900' height='520'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop stop-color='#12452f' offset='0'/><stop stop-color='#2d7c43' offset='1'/></linearGradient></defs><rect width='100%' height='100%' fill='url(#g)'/><text x='50%' y='47%' text-anchor='middle' fill='white' font-family='Arial' font-size='36' font-weight='700'>${label}</text><text x='50%' y='56%' text-anchor='middle' fill='white' font-family='Arial' font-size='20'>Education Media Preview</text></svg>`;
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

function formatGeneratedAt(value) {
  if (!value) {
    return "Just now";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return "Just now";
  }
  return parsed.toLocaleString();
}

function buildOfflineEducationLive(topic, language) {
  const byLanguage = {
    en: {
      summary: `${topic}: Follow a simple observation-first approach, then apply low-risk corrective steps and monitor every few days.`,
      key_points: [
        "Inspect fresh and older leaves separately for pattern differences.",
        "Take clear images before and after action for comparison.",
        "Remove highly affected tissue early to slow spread.",
        "Maintain field hygiene and avoid late evening irrigation.",
        "Re-check after 5-7 days and adjust treatment gradually.",
      ],
    },
    hi: {
      summary: `${topic}: पहले लक्षणों को पहचानें, फिर सुरक्षित सुधारात्मक कदम लें और हर कुछ दिन में निगरानी करें।`,
      key_points: [
        "नई और पुरानी पत्तियों को अलग-अलग देखकर तुलना करें।",
        "कार्रवाई से पहले और बाद में साफ फोटो लें।",
        "ज्यादा संक्रमित हिस्से जल्दी हटाएं।",
        "खेत की सफाई रखें और शाम की सिंचाई कम करें।",
        "5-7 दिन बाद फिर जांच कर योजना अपडेट करें।",
      ],
    },
    ta: {
      summary: `${topic}: முதலில் அறிகுறிகளை கவனித்து, பாதுகாப்பான திருத்த நடவடிக்கைகளை எடுத்து, சில நாட்களுக்கு ஒருமுறை கண்காணிக்கவும்.`,
      key_points: [
        "புதிய மற்றும் பழைய இலைகளை தனித்தனியாக ஒப்பிடுங்கள்.",
        "சிகிச்சைக்கு முன்/பின் தெளிவான புகைப்படம் எடுக்கவும்.",
        "அதிகம் பாதிக்கப்பட்ட பகுதிகளை ஆரம்பத்திலேயே அகற்றவும்.",
        "வயல் சுத்தம் மற்றும் மாலை நீர்ப்பாசன கட்டுப்பாடு அவசியம்.",
        "5-7 நாட்களில் மீண்டும் பரிசோதித்து திட்டத்தை மாற்றவும்.",
      ],
    },
  };

  const locale = byLanguage[language] || byLanguage.en;
  return {
    topic,
    language,
    summary: locale.summary,
    key_points: locale.key_points,
    generated_at: new Date().toISOString(),
  };
}

export default function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem("themeMode") || "dark");
  const [activeTab, setActiveTab] = useState("detect");
  const [region, setRegion] = useState("Tamil Nadu");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [prediction, setPrediction] = useState(null);
  const [history, setHistory] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [community, setCommunity] = useState([]);
  const [growthEntries, setGrowthEntries] = useState([]);
  const [education, setEducation] = useState([]);
  const [selectedEducation, setSelectedEducation] = useState(null);
  const [educationLiveByTopic, setEducationLiveByTopic] = useState({});
  const [educationLiveLoading, setEducationLiveLoading] = useState(false);
  const [advisory, setAdvisory] = useState(null);
  const [chatText, setChatText] = useState("");
  const [chatResponse, setChatResponse] = useState("");
  const [language, setLanguage] = useState("en");
  const [loading, setLoading] = useState(false);
  const [reportPath, setReportPath] = useState("");
  const [weatherRisk, setWeatherRisk] = useState(null);
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [voiceSupported, setVoiceSupported] = useState(true);
  const [selectedVoiceName, setSelectedVoiceName] = useState("");

  const [communityForm, setCommunityForm] = useState({
    farmer_name: "",
    region: "",
    crop_name: "",
    question: "",
  });

  const [growthForm, setGrowthForm] = useState({
    farmer_name: "",
    crop_name: "",
    health_score: 70,
    notes: "",
  });

  useEffect(() => {
    loadInitialData();
    // Minimal offline cache support for rural networks.
    const cached = localStorage.getItem("lastPrediction");
    if (cached) {
      setPrediction(JSON.parse(cached));
    }
  }, []);

  useEffect(() => {
    document.documentElement.classList.remove("light", "dark");
    document.documentElement.classList.add(theme);
    localStorage.setItem("themeMode", theme);
  }, [theme]);

  useEffect(() => {
    const title = selectedEducation?.title || "";
    const needsLive = title === "Disease Identification Basics" || title === "Soil Health Improvement";
    if (!needsLive || educationLiveByTopic[title]) {
      return;
    }

    const loadLiveContent = async () => {
      setEducationLiveLoading(true);
      try {
        const data = await requestEducationLiveContent({
          topic: title,
          language,
          crop_name: prediction?.crop_name || "General crop",
          disease_name: prediction?.disease_name || "General condition",
        });

        setEducationLiveByTopic((prev) => ({ ...prev, [title]: data }));
      } catch {
        setEducationLiveByTopic((prev) => ({ ...prev, [title]: buildOfflineEducationLive(title, language) }));
      } finally {
        setEducationLiveLoading(false);
      }
    };

    void loadLiveContent();
  }, [selectedEducation, language, prediction, educationLiveByTopic]);

  async function regenerateEducationLesson() {
    const title = selectedEducation?.title || "";
    const needsLive = title === "Disease Identification Basics" || title === "Soil Health Improvement";
    if (!needsLive) {
      setStatusMessage("Live AI generation is available for Disease Identification Basics and Soil Health Improvement.");
      return;
    }

    setEducationLiveLoading(true);
    setStatusMessage("");
    setErrorMessage("");

    try {
      const data = await requestEducationLiveContent({
        topic: title,
        language,
        crop_name: prediction?.crop_name || "General crop",
        disease_name: prediction?.disease_name || "General condition",
      });

      setEducationLiveByTopic((prev) => ({ ...prev, [title]: data }));
      setStatusMessage("Live AI lesson regenerated.");
    } catch {
      setEducationLiveByTopic((prev) => ({ ...prev, [title]: buildOfflineEducationLive(title, language) }));
      setStatusMessage("Live AI is unavailable now. Loaded offline lesson content.");
    } finally {
      setEducationLiveLoading(false);
    }
  }

  async function loadInitialData() {
    try {
      const [h, a, c, g, e] = await Promise.all([
        fetchHistory(),
        fetchAlerts(),
        fetchCommunity(),
        fetchGrowth(),
        fetchEducation(),
      ]);
      setHistory(h);
      setAlerts(a);
      setCommunity(c);
      setGrowthEntries(g);
      setEducation(e);
      setSelectedEducation(e[0] || null);
      setErrorMessage("");
    } catch (err) {
      // Keep app interactive even when backend is still warming up.
      console.error(err);
      setErrorMessage("Some modules could not load yet. Please retry in a moment.");
    }
  }

  async function handleTabChange(tabId) {
    setActiveTab(tabId);
    setStatusMessage("");
    setErrorMessage("");

    try {
      const refreshHandlers = {
        alerts: async () => setAlerts(await fetchAlerts()),
        community: async () => setCommunity(await fetchCommunity()),
        growth: async () => setGrowthEntries(await fetchGrowth()),
        education: async () => {
          const latestEducation = await fetchEducation();
          setEducation(latestEducation);
          setSelectedEducation((current) => current || latestEducation[0] || null);
        },
        detect: async () => setHistory(await fetchHistory()),
      };

      const handler = refreshHandlers[tabId];
      if (handler) {
        await handler();
      }
    } catch {
      setErrorMessage("Unable to refresh this module now. Please try again.");
    }
  }

  const confidenceText = useMemo(() => {
    if (!prediction) {
      return "-";
    }
    return `${(prediction.confidence * 100).toFixed(2)}%`;
  }, [prediction]);

  async function onPredict(e) {
    e.preventDefault();
    if (!file) {
      return;
    }
    setLoading(true);
    setStatusMessage("");
    setErrorMessage("");
    try {
      const result = await predictDisease(file, region);
      setPrediction(result);
      localStorage.setItem("lastPrediction", JSON.stringify(result));
      setHistory(await fetchHistory());

      const adv = await requestAdvisory({
        crop_name: result.crop_name,
        disease_name: result.disease_name,
        confidence: result.confidence,
        language,
      });
      setAdvisory(adv);
      setStatusMessage("Detection and advisory completed successfully.");
      setActiveTab("doctor");
    } catch (err) {
      const msg = err?.response?.data?.detail || "Prediction failed. Please try again.";
      setErrorMessage(msg);
    } finally {
      setLoading(false);
    }
  }

  async function onCreateReport() {
    if (!prediction?.prediction_id) {
      return;
    }
    try {
      const result = await createReport(prediction.prediction_id);
      setReportPath(result.report_path);
      globalThis.open(`/api/reports/download?path=${encodeURIComponent(result.report_path)}`, "_blank", "noopener,noreferrer");
      setStatusMessage("Insurance report generated successfully.");
    } catch {
      setErrorMessage("Unable to generate report at the moment.");
    }
  }

  async function onAskChat() {
    if (!chatText.trim()) {
      return;
    }
    const payload = {
      question: chatText,
      language,
      crop_name: prediction?.crop_name || "",
      disease_name: prediction?.disease_name || "",
      region,
      confidence: prediction?.confidence || null,
      health_score: prediction?.health_score || null,
      status_label: prediction?.status_label || "",
    };
    try {
      const res = await requestChat(payload);
      setChatResponse(res.answer);
      setStatusMessage("Assistant response received.");
      speakText(res.answer, language);
    } catch {
      setErrorMessage("Assistant is unavailable right now. Please try again.");
    }
  }

  async function onWeatherCheck() {
    try {
      const res = await requestWeatherRisk({
        crop_name: prediction?.crop_name || "General Crop",
        temperature_c: 29,
        humidity_percent: 83,
        rainfall_mm: 12,
      });
      setWeatherRisk(res);
      setStatusMessage("Weather-based risk updated.");
    } catch {
      setErrorMessage("Unable to fetch weather risk now.");
    }
  }

  async function onSubmitCommunity(e) {
    e.preventDefault();
    try {
      await createCommunity(communityForm);
      setCommunity(await fetchCommunity());
      setCommunityForm({ farmer_name: "", region: "", crop_name: "", question: "" });
      setStatusMessage("Community post published.");
    } catch {
      setErrorMessage("Unable to publish the post now.");
    }
  }

  async function onSubmitGrowth(e) {
    e.preventDefault();
    try {
      await createGrowth({
        ...growthForm,
        health_score: Number(growthForm.health_score),
      });
      setGrowthEntries(await fetchGrowth(growthForm.crop_name));
      setGrowthForm({ farmer_name: "", crop_name: "", health_score: 70, notes: "" });
      setStatusMessage("Growth entry saved.");
    } catch {
      setErrorMessage("Unable to save growth entry now.");
    }
  }

  function speakText(text, lang) {
    const profile = languageMap[lang] || languageMap.en;
    const msg = new SpeechSynthesisUtterance(text);
    msg.lang = profile.locale;
    msg.rate = 0.95;
    msg.pitch = lang === "ta" ? 1 : 1.05;

    const speechSynthesis = getSpeechSynthesis();
    if (!speechSynthesis) {
      setErrorMessage("Speech output is not available in this browser.");
      return;
    }

    const voices = speechSynthesis.getVoices();
    const preferredVoice = voices.find((voice) => profile.voiceTags.some((tag) => voice.lang?.toLowerCase().startsWith(tag.toLowerCase())));
    if (preferredVoice) {
      msg.voice = preferredVoice;
      setSelectedVoiceName(preferredVoice.name);
    }

    speechSynthesis.cancel();
    speechSynthesis.speak(msg);
  }

  function startVoiceInput() {
    const SpeechRecognition = getSpeechRecognitionCtor();
    if (!SpeechRecognition) {
      setVoiceSupported(false);
      setErrorMessage("Speech recognition is not supported in this browser.");
      return;
    }
    const recog = new SpeechRecognition();
    const profile = languageMap[language] || languageMap.en;
    recog.lang = profile.locale;
    recog.interimResults = false;
    recog.maxAlternatives = 1;
    recog.continuous = false;
    recog.onstart = () => {
      setStatusMessage(`Listening in ${profile.label}...`);
      setErrorMessage("");
      setVoiceSupported(true);
    };
    recog.onerror = (event) => {
      setErrorMessage(`Voice input error: ${event.error}`);
    };
    recog.onnomatch = () => {
      setErrorMessage("Could not understand the spoken input. Please try again.");
    };
    recog.onend = () => {
      setStatusMessage("");
    };
    recog.onresult = (event) => {
      setChatText(event.results[0][0].transcript);
    };
    recog.start();
  }

  useEffect(() => {
    const syncVoices = () => {
      const speechSynthesis = getSpeechSynthesis();
      const voices = speechSynthesis?.getVoices?.() || [];
      if (!voices.length) {
        return;
      }
      const profile = languageMap[language] || languageMap.en;
      const preferredVoice = findPreferredVoice(voices, profile);
      if (preferredVoice) {
        setSelectedVoiceName(preferredVoice.name);
      }
    };

    const speechSynthesis = getSpeechSynthesis();
    if (speechSynthesis) {
      speechSynthesis.onvoiceschanged = syncVoices;
      syncVoices();
    }

    return () => {
      const activeSpeechSynthesis = getSpeechSynthesis();
      if (activeSpeechSynthesis) {
        activeSpeechSynthesis.onvoiceschanged = null;
      }
    };
  }, [language]);

  const voiceLabel = languageMap[language]?.label || "English";
  const voiceSuffix = selectedVoiceName ? ` using ${selectedVoiceName}` : "";
  const voiceStatusText = voiceSupported ? `Speech engine ready for ${voiceLabel}${voiceSuffix}.` : "Voice input is unavailable in this browser.";

  return (
    <div className="min-h-screen text-main">
      <header className="px-6 pt-8 pb-6">
        <div
          className={`max-w-7xl mx-auto card border-none ${
            theme === "light"
              ? "bg-white text-main"
              : "bg-gradient-to-r from-[#123f2a] to-[#2d7c43] text-white"
          }`}
        >
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h1 className="font-heading text-2xl md:text-4xl font-bold">AI Smart Agriculture Platform</h1>
              <p className={`mt-2 max-w-3xl ${theme === "light" ? "text-main" : "text-white/95"}`}>
                Real-time crop disease detection, multilingual farmer assistant, smart treatment recommendations, and insurance-ready reports.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setTheme((prev) => (prev === "dark" ? "light" : "dark"))}
              className={`rounded-xl px-4 py-2 font-semibold ${theme === "light" ? "bg-leaf-800 text-white hover:bg-leaf-900" : "bg-black/20 hover:bg-black/30 text-white"}`}
            >
              {theme === "dark" ? <Sun size={16} className="inline mr-2" /> : <Moon size={16} className="inline mr-2" />}
              {theme === "dark" ? "Light Mode" : "Dark Mode"}
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 pb-10 grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-5">
        <aside className="card h-fit">
          <h2 className="font-heading font-semibold text-main mb-3">Modules</h2>
          <div className="space-y-2">
            {tabs.map((t) => {
              const Icon = t.icon;
              const active = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => {
                    void handleTabChange(t.id);
                  }}
                  className={`w-full flex items-center gap-2 p-3 rounded-xl text-left font-semibold transition ${
                    active ? "btn-primary text-white" : "surface-soft text-main hover:opacity-90"
                  }`}
                >
                  <Icon size={18} />
                  <span>{t.title}</span>
                </button>
              );
            })}
          </div>
        </aside>

        <section className="space-y-5">
          {(statusMessage || errorMessage) && (
            <div className={`card ${errorMessage ? "border-red-400" : "border-emerald-400"}`}>
              {statusMessage && <p className="text-emerald-700 font-semibold">{statusMessage}</p>}
              {errorMessage && <p className="text-red-700 font-semibold">{errorMessage}</p>}
            </div>
          )}

          <div className="card">
            <div className="flex flex-wrap items-center gap-3 justify-between">
              <p className="font-semibold text-main">Region</p>
              <input
                value={region}
                onChange={(e) => setRegion(e.target.value)}
                className="rounded-xl px-3 py-2 min-w-48 input-theme"
              />
            </div>
          </div>

          {activeTab === "detect" && (
            <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
              <form className="card" onSubmit={onPredict}>
                <h3 className="text-lg font-heading font-semibold text-main">Upload Leaf Image</h3>
                <input
                  type="file"
                  accept="image/*"
                  className="mt-4 block w-full"
                  onChange={(e) => {
                    const selected = e.target.files?.[0];
                    if (!selected) {
                      return;
                    }
                    setFile(selected);
                    setPreview(URL.createObjectURL(selected));
                  }}
                />
                {preview && <img src={preview} alt="preview" className="mt-4 rounded-xl h-56 w-full object-cover" />}
                <button className="mt-4 btn-primary text-white px-5 py-3 rounded-xl font-bold w-full" disabled={loading}>
                  {loading ? "Analyzing..." : "Detect Disease"}
                </button>
              </form>

              <div className="space-y-5">
                <div className="card">
                  <h3 className="text-lg font-heading font-semibold text-main">Latest Result</h3>
                  <div className="mt-3 text-sm text-muted space-y-1">
                    <p><strong>Crop:</strong> {prediction?.crop_name || "-"}</p>
                    <p><strong>Disease:</strong> {prediction?.disease_name || "-"}</p>
                    <p><strong>Confidence:</strong> {confidenceText}</p>
                    <p><strong>Message:</strong> {prediction?.message || "Upload an image to begin."}</p>
                  </div>
                  {prediction?.uncertain && (
                    <p className="mt-3 text-amber-700 font-semibold">Prediction confidence is low. Please upload a clearer image.</p>
                  )}
                  <div className="mt-4">
                    <button className="btn-secondary text-white px-6 py-4 rounded-2xl font-bold text-lg w-full flex items-center justify-center gap-2 shadow-lg" onClick={onCreateReport} type="button">
                      <FileDown size={20} /> Download PDF Report
                    </button>
                  </div>
                  <div className="mt-3">
                    <button className="btn-primary text-white px-4 py-2 rounded-xl font-semibold w-full" onClick={onWeatherCheck} type="button">
                      <CloudRain size={16} className="inline mr-2" /> Weather Risk
                    </button>
                  </div>
                  {reportPath && <p className="mt-3 text-sm text-emerald-300">PDF report is ready.</p>}
                </div>
                <HealthGauge score={prediction?.health_score || 0} label={prediction?.status_label || "Unknown"} />
                <div className="card">
                  <h4 className="font-semibold text-main">Recent Detections</h4>
                  <div className="mt-2 space-y-2 max-h-44 overflow-auto">
                    {history.slice(0, 6).map((item, idx) => (
                      <div key={`${item.created_at}-${idx}`} className="surface-soft rounded-xl p-2 text-sm">
                        <p className="font-semibold">{item.crop_name} - {item.disease_name}</p>
                        <p className="text-muted">Confidence {(item.confidence * 100).toFixed(1)}% | {item.region}</p>
                      </div>
                    ))}
                    {history.length === 0 && <p className="text-muted text-sm">No detections yet.</p>}
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === "doctor" ? (
            <div className="card">
              <h3 className="text-lg font-heading font-semibold text-main">AI Crop Doctor</h3>
              {advisory ? (
                <div className="mt-3 grid md:grid-cols-2 gap-4">
                  <Block title="Disease Description" items={[advisory.disease_description]} />
                  <Block title="Causes" items={advisory.causes} />
                  <Block title="Organic Treatment" items={advisory.organic_treatment} />
                  <Block title="Recommended Inputs" items={advisory.recommended_inputs} />
                  <Block title="Preventive Practices" items={advisory.preventive_practices} />
                  <Block title="Step-by-Step Plan" items={advisory.step_by_step_plan} />
                </div>
              ) : (
                <p className="text-muted mt-3">Run a prediction first to receive a full advisory.</p>
              )}
            </div>
          ) : null}

          {activeTab === "alerts" && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="card">
                <h3 className="text-lg font-heading font-semibold text-main">Early Disease Alerts</h3>
                <div className="mt-3 space-y-2">
                  {alerts.length === 0 && <p className="text-muted">No outbreak alerts currently.</p>}
                  {alerts.map((a, i) => (
                    <div key={`${a.region}-${i}`} className="rounded-xl p-3 surface-soft">
                      <p className="font-semibold">{a.region}: {a.disease_name}</p>
                      <p className="text-sm">Occurrences: {a.occurrences} | Level: {a.alert_level}</p>
                    </div>
                  ))}
                </div>
              </div>
              <div className="card">
                <h3 className="text-lg font-heading font-semibold text-main">Weather Disease Risk</h3>
                {weatherRisk ? (
                  <div className="space-y-2 mt-3">
                    <p><strong>Risk:</strong> {weatherRisk.risk_level}</p>
                    <p><strong>Reason:</strong> {weatherRisk.reason}</p>
                    <ul className="list-disc ml-5 text-sm">
                      {weatherRisk.actions.map((action) => <li key={action}>{action}</li>)}
                    </ul>
                  </div>
                ) : (
                  <p className="text-muted mt-3">Use Weather Risk in Detect tab after running prediction.</p>
                )}
              </div>
            </div>
          )}

          {activeTab === "voice" && (
            <div className="card">
              <h3 className="text-lg font-heading font-semibold text-main">Farmer Voice Assistant</h3>
              <div className="mt-3 flex gap-2 items-center">
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="rounded-xl px-3 py-2 input-theme"
                >
                  {Object.entries(languageMap).map(([code, item]) => <option key={code} value={code}>{item.label}</option>)}
                </select>
                <button type="button" onClick={startVoiceInput} className="btn-secondary text-white px-4 py-2 rounded-xl font-semibold">
                  <Mic size={16} className="inline mr-2" /> Voice Input
                </button>
              </div>
              <p className="mt-2 text-sm text-muted">{voiceStatusText}</p>
              <textarea
                value={chatText}
                onChange={(e) => setChatText(e.target.value)}
                placeholder="Ask about disease symptoms, treatment, fertilizer or prevention..."
                className="mt-3 w-full rounded-xl p-3 min-h-24 input-theme"
              />
              <button type="button" onClick={onAskChat} className="mt-3 btn-primary text-white px-5 py-2 rounded-xl font-semibold">
                <MessagesSquare size={16} className="inline mr-2" /> Ask Assistant
              </button>
              {chatResponse && (
                <button
                  type="button"
                  onClick={() => speakText(chatResponse, language)}
                  className="mt-3 ml-3 btn-secondary text-white px-5 py-2 rounded-xl font-semibold"
                >
                  <Mic size={16} className="inline mr-2" /> Speak Response Again
                </button>
              )}
              {chatResponse && (
                <div className="mt-4 rounded-xl surface-soft p-3">
                  <p className="font-semibold text-main">Assistant Response</p>
                  <p className="text-sm mt-1 whitespace-pre-wrap">{chatResponse}</p>
                </div>
              )}
            </div>
          )}

          {activeTab === "growth" && (
            <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
              <form className="card" onSubmit={onSubmitGrowth}>
                <h3 className="text-lg font-heading font-semibold text-main">Add Growth Snapshot</h3>
                <Field label="Farmer Name" value={growthForm.farmer_name} onChange={(v) => setGrowthForm({ ...growthForm, farmer_name: v })} />
                <Field label="Crop Name" value={growthForm.crop_name} onChange={(v) => setGrowthForm({ ...growthForm, crop_name: v })} />
                <Field label="Health Score" type="number" value={growthForm.health_score} onChange={(v) => setGrowthForm({ ...growthForm, health_score: v })} />
                <textarea
                  value={growthForm.notes}
                  onChange={(e) => setGrowthForm({ ...growthForm, notes: e.target.value })}
                  className="mt-3 w-full rounded-xl p-2 input-theme"
                  placeholder="Notes"
                />
                <button className="mt-3 btn-primary text-white px-5 py-2 rounded-xl font-semibold w-full">Save Entry</button>
              </form>

              <div className="card">
                <h3 className="text-lg font-heading font-semibold text-main">Timeline</h3>
                <div className="mt-3 space-y-2 max-h-96 overflow-auto">
                  {growthEntries.map((g) => (
                    <div key={g.id} className="rounded-xl p-3 surface-soft">
                      <p className="font-semibold">{g.crop_name} - {g.health_score}/100</p>
                      <p className="text-sm">{g.farmer_name} | {new Date(g.created_at).toLocaleString()}</p>
                      <p className="text-sm text-muted">{g.notes}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === "community" && (
            <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
              <form className="card" onSubmit={onSubmitCommunity}>
                <h3 className="text-lg font-heading font-semibold text-main">Community Knowledge Hub</h3>
                <Field label="Farmer Name" value={communityForm.farmer_name} onChange={(v) => setCommunityForm({ ...communityForm, farmer_name: v })} />
                <Field label="Region" value={communityForm.region} onChange={(v) => setCommunityForm({ ...communityForm, region: v })} />
                <Field label="Crop Name" value={communityForm.crop_name} onChange={(v) => setCommunityForm({ ...communityForm, crop_name: v })} />
                <textarea
                  value={communityForm.question}
                  onChange={(e) => setCommunityForm({ ...communityForm, question: e.target.value })}
                  className="mt-3 w-full rounded-xl p-2 min-h-24 input-theme"
                  placeholder="Share issue or ask question"
                />
                <button className="mt-3 btn-secondary text-white px-5 py-2 rounded-xl font-semibold w-full">Post</button>
              </form>
              <div className="card">
                <h3 className="text-lg font-heading font-semibold text-main">Recent Discussions</h3>
                <div className="mt-3 space-y-2 max-h-96 overflow-auto">
                  {community.map((p) => (
                    <div key={p.id} className="rounded-xl p-3 surface-soft">
                      <p className="font-semibold">{p.farmer_name} ({p.region})</p>
                      <p className="text-sm">Crop: {p.crop_name}</p>
                      <p className="text-sm mt-1">{p.question}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === "education" && (
            <div className="space-y-5">
              <div className="card overflow-hidden">
                <div className="grid lg:grid-cols-[1.15fr_0.85fr] gap-5 items-stretch">
                  <div className="rounded-2xl p-5 bg-gradient-to-br from-[#123f2a] via-[#1f5d38] to-[#3a7d4d] text-white flex flex-col justify-between">
                    <div>
                      <p className="text-xs uppercase tracking-[0.28em] text-white/75">Farmer Education Mode</p>
                      <h3 className="mt-3 text-2xl md:text-3xl font-heading font-bold">Learn with images, video, and practical field guidance</h3>
                      <p className="mt-3 text-white/90 max-w-2xl">
                        Tap a lesson card to view a visual guide. The video lesson is embedded directly in the page for quick, farmer-friendly learning.
                      </p>
                    </div>
                    <div className="mt-6 flex flex-wrap gap-2">
                      {education.map((topic) => (
                        <button
                          key={topic.title}
                          type="button"
                          onClick={() => setSelectedEducation(topic)}
                          className={`rounded-full px-4 py-2 text-sm font-semibold transition border ${selectedEducation?.title === topic.title ? "bg-white text-[#08301d] border-white shadow-lg" : "bg-white/10 text-white border-white/20 hover:bg-white/20 hover:text-white"}`}
                        >
                          {topic.title}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="rounded-2xl overflow-hidden surface-soft min-h-[320px]">
                    {selectedEducation?.video_url ? (
                      <div className="h-full flex flex-col">
                        <iframe
                          src={selectedEducation.video_url}
                          title={selectedEducation.title}
                          className="w-full h-full min-h-[280px]"
                          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                          allowFullScreen
                        />
                        {selectedEducation.youtube_watch_url && (
                          <a
                            href={selectedEducation.youtube_watch_url}
                            target="_blank"
                            rel="noreferrer"
                            className="px-4 py-3 text-sm font-semibold text-emerald-700 underline"
                          >
                            {selectedEducation.youtube_watch_url}
                          </a>
                        )}
                      </div>
                    ) : (
                      <img
                        src={selectedEducation?.image_url}
                        alt={selectedEducation?.title || "Education lesson"}
                        className="w-full h-full min-h-[320px] object-cover"
                        onError={(event) => {
                          event.currentTarget.onerror = null;
                          event.currentTarget.src = getFallbackMediaDataUrl(selectedEducation?.title || "Education");
                        }}
                      />
                    )}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {education.map((topic) => {
                  const preview = topic.thumbnail_url || topic.image_url;
                  return (
                    <button
                      key={topic.title}
                      type="button"
                      onClick={() => setSelectedEducation(topic)}
                      className={`group text-left rounded-2xl overflow-hidden surface-soft transition transform hover:-translate-y-1 hover:shadow-xl ${selectedEducation?.title === topic.title ? "ring-2 ring-emerald-700" : ""}`}
                    >
                      <div className="relative">
                        {preview ? (
                          <img
                            src={preview}
                            alt={topic.title}
                            className="h-44 w-full object-cover"
                            onError={(event) => {
                              event.currentTarget.onerror = null;
                              event.currentTarget.src = getFallbackMediaDataUrl(topic.title);
                            }}
                          />
                        ) : (
                          <div className="h-44 w-full bg-gradient-to-br from-leaf-700 to-leaf-500" />
                        )}
                        <div className="absolute inset-0 bg-gradient-to-t from-black/55 via-black/10 to-transparent" />
                        <div className="absolute left-4 top-4 rounded-full bg-white/95 px-3 py-1 text-xs font-bold text-[#08301d] shadow-md">
                          {getEducationBadgeLabel(topic)}
                        </div>
                      </div>
                      <div className="p-4">
                        <p className="font-heading font-bold text-main text-lg transition-colors duration-200 group-hover:text-white">{topic.title}</p>
                        <p className="mt-2 text-sm text-muted transition-colors duration-200 group-hover:text-white/90">{topic.description}</p>
                      </div>
                    </button>
                  );
                })}
              </div>

              <div className="card">
                <h4 className="text-lg font-heading font-semibold text-main">Practical Learning Tips</h4>
                <div className="mt-3 grid md:grid-cols-3 gap-3 text-sm">
                  <div className="surface-soft rounded-xl p-3">
                    <p className="font-semibold text-main">1. Observe</p>
                    <p className="text-muted mt-1">Compare leaf colour, spots, curling, and spread pattern.</p>
                  </div>
                  <div className="surface-soft rounded-xl p-3">
                    <p className="font-semibold text-main">2. Act Early</p>
                    <p className="text-muted mt-1">Remove infected leaves and follow the correct treatment window.</p>
                  </div>
                  <div className="surface-soft rounded-xl p-3">
                    <p className="font-semibold text-main">3. Track Progress</p>
                    <p className="text-muted mt-1">Retake images after a few days and compare the crop condition.</p>
                  </div>
                </div>
              </div>

              {(selectedEducation?.title === "Disease Identification Basics" || selectedEducation?.title === "Soil Health Improvement") && (
                <div className="card">
                  <div className="flex items-center justify-between gap-3">
                    <h4 className="text-lg font-heading font-semibold text-main">Live AI Lesson: {selectedEducation.title}</h4>
                    <div className="flex items-center gap-3">
                      {educationLiveLoading && <span className="text-sm text-muted">Generating live content...</span>}
                      <button
                        type="button"
                        onClick={() => {
                          void regenerateEducationLesson();
                        }}
                        className="btn-primary text-white px-4 py-2 rounded-xl text-sm font-semibold"
                        disabled={educationLiveLoading}
                      >
                        {educationLiveLoading ? "Regenerating..." : "Regenerate AI Lesson"}
                      </button>
                    </div>
                  </div>

                  {educationLiveByTopic[selectedEducation.title] && (
                    <div className="mt-3 space-y-3">
                      <p className="text-xs text-muted">
                        Last updated: {formatGeneratedAt(educationLiveByTopic[selectedEducation.title].generated_at)}
                      </p>
                      <p className="text-sm text-main leading-relaxed">{educationLiveByTopic[selectedEducation.title].summary}</p>
                      <div className="surface-soft rounded-xl p-3">
                        <p className="font-semibold text-main">Key Points</p>
                        <ul className="mt-2 list-disc ml-5 text-sm text-muted space-y-1">
                          {educationLiveByTopic[selectedEducation.title].key_points.map((point) => (
                            <li key={point}>{point}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function Field({ label, value, onChange, type = "text" }) {
  return (
    <div className="mt-3">
      <label className="text-sm font-semibold text-main">{label}</label>
      <input type={type} value={value} onChange={(e) => onChange(e.target.value)} className="mt-1 w-full rounded-xl px-3 py-2 input-theme" required />
    </div>
  );
}

Field.propTypes = {
  label: PropTypes.string.isRequired,
  value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
  onChange: PropTypes.func.isRequired,
  type: PropTypes.string,
};

function Block({ title, items }) {
  return (
    <div className="rounded-xl surface-soft p-3">
      <p className="font-semibold text-main">{title}</p>
      <ul className="mt-2 list-disc ml-5 text-sm space-y-1">
        {items.map((item, index) => <li key={`${title}-${index}`}>{item}</li>)}
      </ul>
    </div>
  );
}

Block.propTypes = {
  title: PropTypes.string.isRequired,
  items: PropTypes.arrayOf(PropTypes.string).isRequired,
};
