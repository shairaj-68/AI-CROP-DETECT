from __future__ import annotations

import json
from typing import Any, Dict, List

import httpx

from app.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL


class AIAssistant:
    FALLBACK_CROP = "the crop"
    FALLBACK_ISSUE = "the issue"
    FALLBACK_REGION = "your field"

    def __init__(self) -> None:
        self.api_key = OPENROUTER_API_KEY
        self.base_url = OPENROUTER_BASE_URL.rstrip("/")
        self.model = OPENROUTER_MODEL

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def _normalize_language(self, language: str) -> str:
        code = (language or "en").strip().lower()
        if code.startswith("hi"):
            return "hi"
        if code.startswith("ta"):
            return "ta"
        return "en"

    def _language_instruction(self, language: str) -> str:
        if language == "hi":
            return "Reply only in Hindi using simple farmer-friendly words."
        if language == "ta":
            return "Reply only in Tamil using simple farmer-friendly words."
        return "Reply only in English using simple farmer-friendly words."

    def _build_context_block(self, payload: Dict[str, Any]) -> str:
        parts: List[str] = []
        for label, key in [
            ("Crop", "crop_name"),
            ("Disease", "disease_name"),
            ("Region", "region"),
            ("Confidence", "confidence"),
            ("Health score", "health_score"),
            ("Status", "status_label"),
        ]:
            value = payload.get(key)
            if value not in (None, ""):
                parts.append(f"{label}: {value}")

        if not parts:
            return ""

        return "\n".join(parts)

    def _infer_intent(self, question: str) -> str:
        text = question.lower()
        if any(word in text for word in ["treat", "cure", "medicine", "spray", "control"]):
            return "treatment"
        if any(word in text for word in ["cause", "why", "reason", "what happened"]):
            return "cause"
        if any(word in text for word in ["prevent", "avoid", "stop"]):
            return "prevention"
        if any(word in text for word in ["fertilizer", "manure", "nutrient"]):
            return "nutrition"
        if any(word in text for word in ["risk", "serious", "damage", "how bad"]):
            return "severity"
        return "general"

    def _intent_response(self, language: str, intent: str, crop: str, disease: str, region: str) -> str:
        if language == "hi":
            return self._intent_response_hi(intent, crop, disease, region)
        if language == "ta":
            return self._intent_response_ta(intent, crop, disease, region)
        return self._intent_response_en(intent, crop, disease, region)

    def _intent_response_en(self, intent: str, crop: str, disease: str, region: str) -> str:
        if intent == "treatment":
            return (
                f"This looks like a {disease} issue on {crop}.\n"
                f"Today: remove heavily affected leaves, keep the area in {region} dry in the evening, and spray a crop-appropriate treatment if the label fits the disease.\n"
                "Next check: compare new photos in 5 to 7 days."
            )
        if intent == "cause":
            return (
                f"{disease} on {crop} usually increases with humidity, poor airflow, or infected crop debris.\n"
                "Today: isolate the affected area and clean the field edge.\n"
                "Next check: look for new spots or spread after the next irrigation cycle."
            )
        if intent == "prevention":
            return (
                f"To prevent {disease} on {crop}, keep spacing open, water early in the day, and rotate crops.\n"
                "Today: remove sick leaves and sanitize tools.\n"
                "Next check: inspect fresh leaves after 5 days."
            )
        if intent == "nutrition":
            return (
                f"{crop} needs balanced NPK and micronutrients, but avoid pushing high nitrogen while {disease} is active.\n"
                "Today: check soil moisture and leaf color before adding fertilizer.\n"
                "Next check: review growth and new symptoms in 1 week."
            )
        return (
            f"{crop} with {disease} in {region} needs a closer look.\n"
            "Today: capture a clear leaf photo, clean the field area, and avoid late-evening watering.\n"
            "Next check: compare symptoms again in 5 to 7 days."
        )

    def _intent_response_hi(self, intent: str, crop: str, disease: str, region: str) -> str:
        if intent == "treatment":
            return (
                f"यह {crop} में {disease} के लिए है।\n"
                f"आज: संक्रमित पत्तियां हटाएं, सुबह ही छिड़काव करें, और {region} में नमी कम रखें।\n"
                "अगली जांच: 5 से 7 दिन बाद फिर फोटो लेकर तुलना करें।"
            )
        if intent == "cause":
            return (
                f"{crop} में {disease} आमतौर पर नमी, खराब हवा, या संक्रमित पौध अवशेषों से बढ़ता है।\n"
                "आज: खेत में प्रभावित हिस्से अलग करें और सफाई रखें।\n"
                "अगली जांच: नए धब्बे, पीलापन, या फैलाव देखें।"
            )
        if intent == "prevention":
            return (
                f"{crop} में {disease} रोकने के लिए फसल चक्र, साफ औजार, और सुबह की सिंचाई अपनाएं।\n"
                "आज: संक्रमित पत्ते हटाएं और भीड़ कम करें।\n"
                "अगली जांच: 5 दिन में नई पत्तियों पर लक्षण देखें।"
            )
        if intent == "nutrition":
            return (
                f"{crop} के लिए संतुलित NPK और सूक्ष्म पोषक तत्व ज़रूरी हैं, लेकिन {disease} के समय भारी नाइट्रोजन न दें।\n"
                "आज: मिट्टी की नमी और पत्तियों का रंग देखें।\n"
                "अगली जांच: 1 सप्ताह में वृद्धि और नए लक्षण जांचें।"
            )
        return (
            f"{crop} में {disease} के बारे में आपकी बात समझी गई।\n"
            "आज: प्रभावित पत्तियों की साफ तस्वीर लें, खेत की सफाई करें, और पानी सुबह दें।\n"
            "अगली जांच: 5 से 7 दिन में फिर से तुलना करें।"
        )

    def _intent_response_ta(self, intent: str, crop: str, disease: str, region: str) -> str:
        if intent == "treatment":
            return (
                f"இது {crop} இல் உள்ள {disease} க்கான பதில்.\n"
                f"இன்று: பாதிக்கப்பட்ட இலைகளை அகற்றவும், காலை நேரத்தில் தெளிக்கவும், {region} பகுதியில் ஈரப்பதத்தை குறைக்கவும்.\n"
                "அடுத்த பரிசோதனை: 5 முதல் 7 நாட்களில் மீண்டும் படம் எடுத்து ஒப்பிடுங்கள்."
            )
        if intent == "cause":
            return (
                f"{crop} இல் {disease} பெரும்பாலும் அதிக ஈரப்பதம், காற்றோட்டம் குறைவு, அல்லது பாதிக்கப்பட்ட செடி அவசிஷ்டங்களால் ஏற்படுகிறது.\n"
                "இன்று: பாதிக்கப்பட்ட பகுதிகளை தனிமைப்படுத்தி சுத்தமாக வைத்திருக்கவும்.\n"
                "அடுத்த பரிசோதனை: புதிய புள்ளிகள், மஞ்சள் நிறம், பரவல் உள்ளதா பாருங்கள்."
            )
        if intent == "prevention":
            return (
                f"{crop} இல் {disease} தடுக்க பயிர் சுழற்சி, சுத்தமான கருவிகள், காலை நீர்ப்பாசனம் உதவும்.\n"
                "இன்று: பாதிக்கப்பட்ட இலைகளை அகற்றி நெருக்கத்தை குறைக்கவும்.\n"
                "அடுத்த பரிசோதனை: 5 நாட்களில் புதிய இலைகளை பாருங்கள்."
            )
        if intent == "nutrition":
            return (
                f"{crop} க்கு சமநிலையான NPK மற்றும் நுண்ணூட்டச்சத்துகள் தேவை, ஆனால் {disease} நேரத்தில் அதிக நைட்ரஜன் தவிர்க்கவும்.\n"
                "இன்று: மண்ணின் ஈரப்பதம் மற்றும் இலை நிறத்தை சரிபார்க்கவும்.\n"
                "அடுத்த பரிசோதனை: 1 வாரத்தில் வளர்ச்சி மற்றும் புதிய அறிகுறிகளைப் பாருங்கள்."
            )
        return (
            f"{crop} இல் {disease} பற்றி உங்கள் கேள்வி புரிந்தது.\n"
            "இன்று: பாதிக்கப்பட்ட இலைகளை படம் எடுத்து, வயலை சுத்தப்படுத்தி, காலை நீர்ப்பாசனம் செய்யவும்.\n"
            "அடுத்த பரிசோதனை: 5 முதல் 7 நாட்களில் மீண்டும் ஒப்பிடுங்கள்."
        )

    async def chat(self, prompt: str, language: str = "en", context: Dict[str, Any] | None = None) -> str:
        language_code = self._normalize_language(language)
        context = context or {}
        intent = self._infer_intent(prompt)
        context_block = self._build_context_block(context)

        if not self.enabled:
            return self._fallback_chat(language_code, context, intent)

        sys = (
            "You are an expert agricultural assistant for farmers. "
            "Explain in simple, practical terms and keep answers precise. "
            "Do not sound generic or canned. Answer the exact user question. "
            "Use the crop/disease context if provided. "
            "Avoid phrases like 'as an AI' or 'here are some tips' unless absolutely necessary. "
            "Prefer concrete actions, quantities, symptoms, and time frames when possible. "
            f"{self._language_instruction(language_code)}"
        )

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": sys},
                {
                    "role": "user",
                    "content": (
                        f"Language: {language_code}\n"
                        f"Intent: {intent}\n"
                        f"User question: {prompt}\n"
                        f"Context:\n{context_block or 'No detection context available.'}\n"
                        "Format the answer as 3 short sections:\n"
                        "1) What it means\n2) What to do today\n3) Prevention / next check\n"
                        "Keep it direct and specific."
                    ),
                },
            ],
            "temperature": 0.15,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                res = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                res.raise_for_status()
                data = res.json()
            answer = self._normalize_text(str(data["choices"][0]["message"]["content"]).strip(), language_code)
            return self._make_more_precise(answer, context, language_code, intent)
        except Exception:
            return self._fallback_chat(language_code, context, intent)

    async def advisory(self, crop_name: str, disease_name: str, confidence: float, language: str = "en") -> Dict[str, Any]:
        language_code = self._normalize_language(language)
        prompt = (
            "Return a compact JSON object with keys: "
            "disease_description, causes, organic_treatment, recommended_inputs, "
            "preventive_practices, step_by_step_plan. "
            f"Crop: {crop_name}. Disease: {disease_name}. Confidence: {confidence:.2f}. "
            "Keep it safe and practical for small farmers. "
            f"{self._language_instruction(language_code)}"
        )

        if not self.enabled:
            return self._fallback_advisory(crop_name, disease_name, language_code)

        sys = f"You are an agronomist assistant. Return valid JSON only. {self._language_instruction(language_code)}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": sys},
                {"role": "user", "content": f"Language: {language_code}\n{prompt}"},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                res.raise_for_status()
                data = res.json()
            text = str(data["choices"][0]["message"]["content"])
            parsed = json.loads(text)
            return self._normalize_advisory(parsed, language_code)
        except Exception:
            return self._fallback_advisory(crop_name, disease_name, language_code)

    def _normalize_advisory(self, payload: Dict[str, Any], language: str) -> Dict[str, Any]:
        def arr(key: str) -> List[str]:
            value = payload.get(key, [])
            if isinstance(value, list):
                return [self._normalize_text(str(v), language) for v in value][:6]
            if value:
                return [self._normalize_text(str(value), language)]
            return []

        return {
            "disease_description": self._normalize_text(str(payload.get("disease_description", "No description available.")).strip(), language),
            "causes": arr("causes"),
            "organic_treatment": arr("organic_treatment"),
            "recommended_inputs": arr("recommended_inputs"),
            "preventive_practices": arr("preventive_practices"),
            "step_by_step_plan": arr("step_by_step_plan"),
        }

    def _fallback_chat(self, language: str, context: Dict[str, Any], intent: str) -> str:
        crop = str(context.get("crop_name") or self.FALLBACK_CROP).strip() or self.FALLBACK_CROP
        disease = str(context.get("disease_name") or self.FALLBACK_ISSUE).strip() or self.FALLBACK_ISSUE
        region = str(context.get("region") or self.FALLBACK_REGION).strip() or self.FALLBACK_REGION

        return self._intent_response(language, intent, crop, disease, region)

    def _fallback_advisory(self, crop_name: str, disease_name: str, language: str) -> Dict[str, Any]:
        if language == "hi":
            return {
                "disease_description": f"{crop_name} में {disease_name} समय पर उपचार न करने पर उपज कम कर सकता है।",
                "causes": [
                    "नमी अधिक होना और हवा का कम चलना",
                    "खेत में संक्रमित पत्तियों का रह जाना",
                    "असंतुलित खाद और पौधों पर तनाव",
                ],
                "organic_treatment": [
                    "बहुत संक्रमित पत्तियां हटाकर नष्ट करें",
                    "लेबल के अनुसार नीम-आधारित या जैव फफूंदनाशी छिड़कें",
                    "पानी सुबह दें और पौधों की दूरी ठीक रखें",
                ],
                "recommended_inputs": [
                    "फसल-विशेष रोग नियंत्रण दवा",
                    "संतुलित NPK और सूक्ष्म पोषक तत्व",
                    "तनाव कम करने वाला जैव-उत्तेजक",
                ],
                "preventive_practices": [
                    "रोग-प्रतिरोधी बीज/किस्म चुनें",
                    "फसल चक्र अपनाएं",
                    "औजारों को साफ रखें",
                ],
                "step_by_step_plan": [
                    "संक्रमित हिस्सों की पहचान करें",
                    "तुरंत पहला उपचार करें",
                    "5 से 7 दिन बाद फिर जांचें",
                    "फोटो लेकर रिकॉर्ड रखें",
                ],
            }

        if language == "ta":
            return {
                "disease_description": f"{crop_name} இல் {disease_name} சரியான நேரத்தில் சிகிச்சை அளிக்கவில்லை என்றால் மகசூல் குறையலாம்.",
                "causes": [
                    "அதிக ஈரப்பதம் மற்றும் காற்றோட்டம் குறைவு",
                    "பாதிக்கப்பட்ட இலைகள் வயலில் தங்குவது",
                    "சமநிலையற்ற உரம் மற்றும் செடி அழுத்தம்",
                ],
                "organic_treatment": [
                    "அதிகம் பாதிக்கப்பட்ட இலைகளை அகற்றி அழிக்கவும்",
                    "லேபிள் வழிகாட்டல்படி வேப்ப எண்ணெய் அல்லது உயிர் பூஞ்சைநாசினி தெளிக்கவும்",
                    "காலை நீர்ப்பாசனம் செய்து செடிகள் இடைவெளியை சரியாக வைத்துக்கொள்ளவும்",
                ],
                "recommended_inputs": [
                    "பயிர்-சார்ந்த நோய் கட்டுப்பாட்டு மருந்து",
                    "சமநிலையான NPK மற்றும் நுண் சத்துகள்",
                    "அழுத்தம் குறைக்கும் உயிர் ஊக்கி",
                ],
                "preventive_practices": [
                    "நோய் எதிர்ப்பு விதை/இனத்தைத் தேர்வு செய்யவும்",
                    "பயிர் சுழற்சி பின்பற்றவும்",
                    "கருவிகளை சுத்தமாக வைத்திருக்கவும்",
                ],
                "step_by_step_plan": [
                    "பாதிக்கப்பட்ட பகுதிகளை அடையாளம் காணவும்",
                    "உடனடியாக முதல் சிகிச்சை செய்யவும்",
                    "5 முதல் 7 நாட்களில் மீண்டும் பரிசோதிக்கவும்",
                    "புகைப்படங்களுடன் பதிவு வைத்திருக்கவும்",
                ],
            }

        return {
            "disease_description": f"{disease_name} in {crop_name} can reduce yield if untreated.",
            "causes": [
                "High humidity and poor air circulation",
                "Infected plant debris in field",
                "Imbalanced fertilization and plant stress",
            ],
            "organic_treatment": [
                "Remove and destroy heavily infected leaves",
                "Spray neem oil or bio-fungicide as per label",
                "Improve spacing and morning irrigation practices",
            ],
            "recommended_inputs": [
                "Crop-specific fungicide or bactericide",
                "Balanced NPK with micronutrients",
                "Biostimulant for stress recovery",
            ],
            "preventive_practices": [
                "Use disease-resistant seed varieties",
                "Rotate crops and avoid repeated monocropping",
                "Keep tools sanitized between plots",
            ],
            "step_by_step_plan": [
                "Inspect field and mark infected zones",
                "Apply first treatment dose immediately",
                "Re-check after 5 to 7 days and repeat if needed",
                "Document photos for monitoring and claims",
            ],
        }

    def _normalize_text(self, text: str, language: str) -> str:
        value = str(text).strip()
        if language == "hi":
            return value.replace("English", "अंग्रेज़ी")
        if language == "ta":
            return value.replace("English", "ஆங்கிலம்")
        return value

    def _make_more_precise(self, answer: str, context: Dict[str, Any], language: str, intent: str) -> str:
        if not answer:
            return self._fallback_chat(language, context, intent)

        if language == "en" and intent != "general" and context.get("crop_name"):
            crop = str(context.get("crop_name") or self.FALLBACK_CROP)
            disease = str(context.get("disease_name") or self.FALLBACK_ISSUE)
            region = str(context.get("region") or self.FALLBACK_REGION)
            if crop.lower() not in answer.lower() or disease.lower() not in answer.lower():
                return (
                    f"For {crop} with {disease} in {region}:\n"
                    f"{answer}\n"
                    "If you want, send one clearer photo and I will narrow it down further."
                )

        return answer
