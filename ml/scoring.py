"""Sleep Health Score (0-100) and personalised, rule-based tips.

The score is a transparent formula (not ML) so it's easy to explain:
    Sleep duration      30 pts  (7-9 hours is ideal)
    Sleep quality       25 pts  (self-rated 1-10)
    Stress              20 pts  (lower is better)
    Physical activity   10 pts  (60+ min/day is full marks)
    Daily steps         10 pts  (10,000 steps is full marks)
    Resting heart rate   5 pts  (60-80 bpm is ideal)
"""


def _clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def sleep_score(d: dict) -> dict:
    hours = d["Sleep Duration"]
    if 7 <= hours <= 9:
        duration = 1.0
    elif hours < 7:
        duration = _clamp((hours - 4) / 3)       # 4h -> 0, 7h -> 1
    else:
        duration = _clamp(1 - (hours - 9) / 3)   # 9h -> 1, 12h -> 0

    quality = _clamp((d["Quality of Sleep"] - 1) / 9)
    stress = _clamp((10 - d["Stress Level"]) / 9)
    activity = _clamp(d["Physical Activity Level"] / 60)
    steps = _clamp(d["Daily Steps"] / 10000)
    hr = d["Heart Rate"]
    heart = 1.0 if 60 <= hr <= 80 else _clamp(1 - min(abs(hr - 60), abs(hr - 80)) / 20)

    parts = {
        "Sleep duration": round(duration * 30, 1),
        "Sleep quality": round(quality * 25, 1),
        "Stress": round(stress * 20, 1),
        "Physical activity": round(activity * 10, 1),
        "Daily steps": round(steps * 10, 1),
        "Heart rate": round(heart * 5, 1),
    }
    maxima = {"Sleep duration": 30, "Sleep quality": 25, "Stress": 20,
              "Physical activity": 10, "Daily steps": 10, "Heart rate": 5}
    total = round(sum(parts.values()))
    if total >= 80:
        label = "Excellent"
    elif total >= 65:
        label = "Good"
    elif total >= 50:
        label = "Average"
    else:
        label = "Poor"
    return {
        "score": total,
        "label": label,
        "breakdown": [{"name": k, "points": v, "max": maxima[k]} for k, v in parts.items()],
    }


DISORDER_INFO = {
    "None": "No sleep disorder pattern detected. Keep up your healthy habits!",
    "Insomnia": "Your profile matches insomnia: difficulty falling or staying asleep. "
                "It is often linked to stress, irregular routines and screen use at night.",
    "Sleep Apnea": "Your profile matches sleep apnea: breathing repeatedly stops and starts "
                   "during sleep. It is often linked to high BMI and high blood pressure. "
                   "Please consult a doctor for a proper sleep study.",
}


def health_tips(d: dict, prediction: str) -> list[dict]:
    tips = []

    def add(category, priority, text):
        tips.append({"category": category, "priority": priority, "text": text})

    if d["Sleep Duration"] < 6:
        add("Sleep", "high", "You sleep less than 6 hours. Aim for 7-8 hours by fixing a regular bedtime.")
    elif d["Sleep Duration"] < 7:
        add("Sleep", "medium", "Try to add 30-60 minutes of sleep to reach the healthy 7-9 hour range.")
    elif d["Sleep Duration"] > 9:
        add("Sleep", "medium", "Sleeping more than 9 hours regularly can signal poor sleep quality. Keep a consistent wake-up time.")

    if d["Quality of Sleep"] <= 5:
        add("Sleep", "high", "Low sleep quality: avoid screens 1 hour before bed and keep your room dark, cool and quiet.")

    if d["Stress Level"] >= 7:
        add("Stress", "high", "High stress level. Try 10 minutes of meditation or deep breathing (4-7-8 method) before bed.")
    elif d["Stress Level"] >= 5:
        add("Stress", "medium", "Moderate stress. Short breaks, journaling or a walk in the evening can help you unwind.")

    if d["Daily Steps"] < 5000:
        add("Activity", "high", "You walk under 5,000 steps a day. A 30-minute daily walk can noticeably improve sleep.")
    elif d["Daily Steps"] < 8000:
        add("Activity", "medium", "Push your daily steps towards 8,000-10,000.")

    if d["Physical Activity Level"] < 30:
        add("Activity", "medium", "Get at least 30 minutes of physical activity a day, but finish workouts 2-3 hours before bed.")

    if d["BMI Category"] in ("Overweight", "Obese"):
        add("Health", "high" if d["BMI Category"] == "Obese" else "medium",
            "A higher BMI is a major risk factor for sleep apnea. A balanced diet and regular exercise help.")

    if d["Systolic BP"] >= 130 or d["Diastolic BP"] >= 85:
        add("Health", "medium", "Your blood pressure is above normal. Reduce salt and caffeine and get it checked regularly.")

    if d["Heart Rate"] > 80:
        add("Health", "medium", "Your resting heart rate is high. Regular cardio and less caffeine can lower it.")

    if prediction == "Insomnia":
        add("Doctor", "high", "If trouble sleeping lasts more than 3 weeks, talk to a doctor about CBT-I (therapy for insomnia).")
    elif prediction == "Sleep Apnea":
        add("Doctor", "high", "Loud snoring or daytime tiredness? Ask a doctor about a sleep study (polysomnography).")

    if not tips:
        add("General", "low", "Great habits! Keep a consistent sleep schedule, even on weekends.")

    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(tips, key=lambda t: order[t["priority"]])
