"""AI Sleep Consultant & Circadian Lifestyle Doctor (GenAI).

Provides personalized, clinical-grade sleep medicine consultations by combining:
  1. Patient biometric and lifestyle inputs.
  2. Machine Learning predictions, confidence, and class probabilities.
  3. Explainable AI (SHAP) feature contributions.
  4. Clinical sleep hygiene and circadian rhythm science.

Features:
  - 100% FREE: Integrates with Google Gemini 1.5 Flash (free tier on Google AI Studio).
  - Zero-Cost / Offline Fallback: If no API key is provided or offline during viva/demo,
    an intelligent clinical reasoning engine generates a comprehensive, personalized
    consultation report in either English or Hindi without any network dependency.
"""
import os
import json
import urllib.request
import urllib.error
from typing import Optional, Dict, Any, List

import os
import json
import urllib.request
import urllib.error
from typing import Optional, Dict, Any, List

def _is_hindi(query: Optional[str], lang: str) -> bool:
    if lang == "hi":
        return True
    if not query:
        return False
    # Check for Devanagari characters
    if any("\u0900" <= ch <= "\u097f" for ch in query):
        return True
    # Common Hindi / Hinglish keywords
    hinglish_keywords = {
        "nind", "neend", "kru", "karu", "kare", "karna", "kya", "kyu", "kyun",
        "kaise", "soye", "soya", "sone", "mujhe", "mera", "meri", "mere", "hai",
        "hain", "aati", "aata", "hoti", "hota", "baje", "raat", "subah", "subh",
        "din", "samay", "batao", "btao", "plz", "pls", "madad", "upay", "ilaj",
        "problem", "dikkat", "pareshani", "nahi", "nii", "ni", "bhi", "aur"
    }
    words = set(query.lower().replace("?", " ").replace(".", " ").replace(",", " ").split())
    return len(words.intersection(hinglish_keywords)) > 0


def _build_prompt(
    patient: Dict[str, Any],
    prediction: str,
    confidence: float,
    probabilities: Dict[str, float],
    shap_contributions: Optional[List[Dict[str, Any]]],
    user_query: Optional[str],
    language: str = "en"
) -> str:
    is_hi = _is_hindi(user_query, language)

    top_shap = ""
    if shap_contributions:
        top_factors = [
            f"{item.get('feature')}: impact of {item.get('impact', 0):+.2f} points (value: {item.get('value')})"
            for item in shap_contributions[:3]
        ]
        top_shap = ", ".join(top_factors)
    else:
        top_shap = "Balanced physiological metrics"

    if is_hi:
        lang_rule = (
            "LANGUAGE REQUIREMENT: The user communicated in Hindi/Hinglish. "
            "You MUST reply in simple, warm, natural HINDI (सरल और समझने में आसान हिंदी में जवाब दें). "
            "Do NOT write in English."
        )
    else:
        lang_rule = "LANGUAGE REQUIREMENT: Respond in clear, crisp, and direct ENGLISH."

    prompt = f"""You are Dr. SleepSense, a helpful clinical sleep health specialist.
{lang_rule}

CRITICAL INSTRUCTIONS:
- Keep the response SHORT, CLEAR, and DIRECT TO THE POINT (under 15-20 lines total).
- Avoid long introductory fluff, repetitive lectures, and overly dense academic essays.
- Keep bullet points practical and easy for a student/individual to follow immediately.

PATIENT METRICS:
- Machine Learning Prediction: {prediction} ({confidence * 100:.0f}% confidence)
- Sleep Duration: {patient.get('sleep_duration', 'N/A')} hours | Sleep Quality: {patient.get('sleep_quality', 'N/A')}/10
- Stress Level: {patient.get('stress', 'N/A')}/10 | Blood Pressure: {patient.get('systolic', 'N/A')}/{patient.get('diastolic', 'N/A')} mmHg
- Steps: {patient.get('daily_steps', 'N/A')} steps/day
- Top Biomarker Drivers: {top_shap}

USER'S QUESTION:
"{user_query if user_query else 'General advice'}"

FORMAT YOUR RESPONSE IN EXACTLY THESE 3 SHORT SECTIONS:
### 🩺 {'नतीजा और मुख्य कारण' if is_hi else 'Prediction & Primary Cause'}
- (1-2 clear bullet points: {prediction} prediction kyu aayi aur kaunse 1-2 factors ne sabse zyada asar dala)

### ⏰ {'24-घंटे का आसान रूटीन' if is_hi else '24-Hour Actionable Routine'}
- **{'सुबह' if is_hi else 'Morning'}:** (1 crisp actionable point)
- **{'दोपहर' if is_hi else 'Afternoon'}:** (1 crisp actionable point, e.g. caffeine cutoff)
- **{'सोने से पहले' if is_hi else 'Bedtime'}:** (1 crisp actionable point, e.g. screens/lights)

### 💬 {'आपके सवाल का सीधा जवाब' if is_hi else 'Direct Answer to Your Question'}
- (Direct, 1-2 sentence practical answer addressing: "{user_query if user_query else 'better sleep'}")
"""
    return prompt


def _generate_offline_consultation(
    patient: Dict[str, Any],
    prediction: str,
    confidence: float,
    probabilities: Dict[str, float],
    shap_contributions: Optional[List[Dict[str, Any]]],
    user_query: Optional[str],
    language: str = "en"
) -> str:
    """Intelligent On-Device Clinical Narrative Synthesizer.
    Provides concise, clear, and direct consultation without fluff.
    """
    is_hi = _is_hindi(user_query, language)
    sleep_dur = patient.get("sleep_duration", 7.0)
    quality = patient.get("sleep_quality", 7)
    stress = patient.get("stress", 5)
    sys = patient.get("systolic", 120)
    dia = patient.get("diastolic", 80)
    steps = patient.get("daily_steps", 7000)

    top_drivers = []
    if shap_contributions:
        for item in shap_contributions[:2]:
            f_name = item.get("feature", "")
            imp = item.get("impact", 0)
            sign = "increased risk" if imp > 0 else "reduced risk"
            top_drivers.append(f"{f_name} ({sign})")
    drivers_str = ", ".join(top_drivers) if top_drivers else "standard biometric balance"

    if is_hi:
        # Hindi Concise
        if prediction == "Insomnia":
            cause = f"AI मॉडल ने **Insomnia (अनिद्रा)** डिटेक्ट किया है ({confidence*100:.0f}% confidence)। इसका मुख्य कारण कम नींद ({sleep_dur} घंटे) और तनाव ({stress}/10) है।"
        elif prediction == "Sleep Apnea":
            cause = f"AI मॉडल ने **Sleep Apnea** का रिस्क डिटेक्ट किया है ({confidence*100:.0f}% confidence)। इसका मुख्य कारण ब्लड प्रेशर ({sys}/{dia} mmHg) और वजन/BMI है।"
        else:
            cause = f"AI मॉडल के अनुसार आपकी नींद का पैटर्न **सामान्य (Healthy)** है ({confidence*100:.0f}% confidence)।"

        user_ans = f"{user_query}: Roz raat ko ek hi samay par bistar par jayein, sone se 1 ghanta pehle mobile screen band karein aur subah 15 minute dhoop lein." if user_query else "Roz niyamit samay par soyein aur stress kam rakhein."

        return f"""### 🩺 नतीजा और मुख्य कारण

- {cause}
- मुख्य बायोमार्कर प्रभाव: {drivers_str}।

### ⏰ 24-घंटे का आसान रूटीन

- **सुबह (Morning):** उठते ही 15 मिनट धूप लें और पानी पिएं, ताकि बॉडी क्लॉक सेट हो।
- **दोपहर (Afternoon):** दोपहर 2:00 बजे के बाद चाय/कॉफ़ी बिल्कुल न लें।
- **सोने से पहले (Bedtime):** सोने से 1 घंटे पहले फोन दूर रखें और कमरे को ठंडा व शांत रखें।

### 💬 आपके सवाल का सीधा जवाब

- {user_ans}
"""
    else:
        # English Concise
        if prediction == "Insomnia":
            cause = f"The model detected **Insomnia** with **{confidence*100:.0f}% confidence**, primarily driven by short sleep duration ({sleep_dur}h) and elevated stress ({stress}/10)."
        elif prediction == "Sleep Apnea":
            cause = f"The model detected **Sleep Apnea** risk with **{confidence*100:.0f}% confidence**, influenced by blood pressure ({sys}/{dia} mmHg) and BMI."
        else:
            cause = f"The model indicates a **Healthy (No Disorder)** sleep architecture with **{confidence*100:.0f}% confidence**."

        user_ans = f"Regarding '{user_query}': Maintain a strict wake-up time daily, avoid screens 1 hour before bed, and eliminate caffeine after 2 PM." if user_query else "Maintain a consistent sleep schedule and manage evening stress."

        return f"""### 🩺 Prediction & Primary Cause

- {cause}
- Key contributing factors: {drivers_str}.

### ⏰ 24-Hour Actionable Routine

- **Morning:** Get 10–15 minutes of outdoor sunlight within 30 minutes of waking.
- **Afternoon:** Stop all caffeine intake by 2:00 PM to clear adenosine receptors.
- **Bedtime:** Disconnect from screens 60 minutes before bed; keep room cool (18–20°C).

### 💬 Direct Answer to Your Question

- {user_ans}
"""

def get_ai_consultation(
    patient: Dict[str, Any],
    prediction: str,
    confidence: float,
    probabilities: Dict[str, float],
    shap_contributions: Optional[List[Dict[str, Any]]] = None,
    user_query: Optional[str] = None,
    language: str = "en",
    api_key: Optional[str] = None
) -> Dict[str, Any]:
    """Generates an AI consultation report.
    Tries Google Gemini 1.5 Flash first if an API key is provided,
    otherwise uses the on-device Clinical CoT Engine for 100% free reliability.
    """
    key = (api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    
    live_error = None
    if key:
        prompt = _build_prompt(
            patient, prediction, confidence, probabilities,
            shap_contributions, user_query, language
        )
        
        # 1. Try official google-genai SDK first
        try:
            from google import genai
            client = genai.Client(api_key=key)
            for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                    )
                    if response and response.text:
                        return {
                            "consultation": response.text,
                            "source": f"Google Gemini ({model_name} Live)",
                            "is_live_gemini": True,
                            "language": language
                        }
                except Exception as me:
                    live_error = str(me)
                    print(f"GenAI SDK {model_name} note: {live_error}")
        except Exception as sdk_err:
            live_error = str(sdk_err)
            print(f"GenAI SDK init note: {live_error}")

        # 2. Try direct HTTP fallback
        for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.4, "maxOutputTokens": 1024}
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                    return {
                        "consultation": text,
                        "source": f"Google Gemini ({model_name} Live)",
                        "is_live_gemini": True,
                        "language": language
                    }
            except Exception as e:
                live_error = str(e)
                print(f"Direct HTTP {model_name} note: {live_error}")
            
    # Zero-Cost On-Device Generation (100% free, works offline without API key)
    text = _generate_offline_consultation(
        patient, prediction, confidence, probabilities,
        shap_contributions, user_query, language
    )
    source_name = "Dr. SleepSense Clinical AI Specialist (Zero-Cost / Offline Ready)"
    if live_error:
        source_name = f"Dr. SleepSense Clinical AI (Offline mode - Gemini note: {live_error[:35]})"
    return {
        "consultation": text,
        "source": source_name,
        "is_live_gemini": False,
        "language": language
    }
