"""Doctor screening: standard questionnaires that tell the user whether to see a doctor.

This is separate from the ML model on purpose. The model was trained on a small
synthetic dataset; these screening tools are what doctors actually use.

1. STOP-BANG (Chung et al., 2008/2016): the most widely used screening
   questionnaire for obstructive sleep apnea. 8 yes/no items:
     S nore loudly, T ired during the day, O bserved stopped breathing,
     P ressure (high blood pressure), B MI > 35, A ge > 50, N eck > 40 cm, G ender male.
   Score 0-2 = low risk, 3-4 = intermediate, 5-8 = high.
   Also high: 2+ of the first four (S, T, O, P) plus male, BMI > 35 or neck > 40 cm.

2. Insomnia check based on the diagnostic criteria for chronic insomnia
   (DSM-5 / ICSD-3): trouble falling asleep, staying asleep or waking too early,
   at least 3 nights a week, for at least 3 months, affecting the day, even though
   there is enough opportunity to sleep.

3. Red flags: symptoms that should be checked by a doctor whatever the scores say.
"""

STOP_ITEMS = ["snoring", "tired", "observed", "pressure"]
BANG_ITEMS = ["bmi_over_35", "age_over_50", "neck_over_40", "male"]

RED_FLAGS = ["drowsy_driving", "restless_legs", "sleep_attacks", "dream_enactment", "low_mood"]

# English texts for the PDF report (the web page translates the codes itself)
RISK_TEXT = {
    "low": "Low risk of obstructive sleep apnea.",
    "intermediate": "Intermediate risk of obstructive sleep apnea. Mention it to a doctor.",
    "high": "High risk of obstructive sleep apnea. Please see a doctor about a sleep study.",
}
INSOMNIA_TEXT = {
    "chronic": "Your answers match the pattern of chronic insomnia. See a doctor: CBT-I "
               "(cognitive behavioural therapy for insomnia) is the first-choice treatment.",
    "short_term": "Your answers match short-term insomnia. It often improves with better habits; "
                  "see a doctor if it lasts 3 months or more.",
    "no_opportunity": "You don't have enough time or a suitable place to sleep. This is sleep "
                      "deprivation, not insomnia: fix your schedule and sleep environment first.",
    "none": "No signs of insomnia.",
}
FLAG_TEXT = {
    "drowsy_driving": "Falling asleep (or nearly) while driving: do not drive when sleepy and see a doctor soon.",
    "restless_legs": "Urge to move your legs at night: possible restless legs syndrome.",
    "sleep_attacks": "Sudden sleep attacks or muscle weakness with emotions: possible narcolepsy.",
    "dream_enactment": "Acting out dreams or injuries during sleep: needs a doctor's check.",
    "low_mood": "Low mood for 2+ weeks: please talk to a doctor or call Tele-MANAS 14416 (free, 24x7, India).",
}
RECOMMENDATION_TEXT = {
    "urgent": "See a doctor soon.",
    "see_doctor": "We recommend seeing a doctor.",
    "discuss": "Mention your sleep at your next doctor visit.",
    "none": "No warning signs found.",
}


def stop_bang(a: dict) -> dict:
    stop = sum(bool(a.get(k)) for k in STOP_ITEMS)
    score = stop + sum(bool(a.get(k)) for k in BANG_ITEMS)
    risk = "high" if score >= 5 else "intermediate" if score >= 3 else "low"
    if stop >= 2 and (a.get("male") or a.get("bmi_over_35") or a.get("neck_over_40")):
        risk = "high"
    return {"score": score, "max": 8, "risk": risk,
            "yes": [k for k in STOP_ITEMS + BANG_ITEMS if a.get(k)]}


def insomnia(a: dict) -> str:
    if not a.get("insomnia_symptoms"):
        return "none"
    if not a.get("enough_opportunity", True):
        return "no_opportunity"
    if not a.get("daytime_impact"):
        return "none"
    if a.get("nights_3_plus") and a.get("months_3_plus"):
        return "chronic"
    return "short_term"


def screen(a: dict) -> dict:
    sb = stop_bang(a)
    ins = insomnia(a)
    flags = [f for f in RED_FLAGS if a.get(f)]
    if "drowsy_driving" in flags or "low_mood" in flags:
        rec = "urgent"
    elif sb["risk"] == "high" or ins == "chronic" or flags:
        rec = "see_doctor"
    elif sb["risk"] == "intermediate" or ins == "short_term":
        rec = "discuss"
    else:
        rec = "none"
    # Which kind of doctor helps with what was found
    doctors = []
    if sb["risk"] != "low":
        doctors.append("sleep_specialist")
    if ins in ("chronic", "short_term"):
        doctors.append("cbti")
    if "low_mood" in flags:
        doctors.append("mental_health")
    if rec != "none" and not doctors:
        doctors.append("general_physician")
    return {"stop_bang": sb, "insomnia": ins, "red_flags": flags, "recommendation": rec, "doctors": doctors}


def screening_lines(result: dict) -> list[str]:
    """Plain-English summary used by the PDF report."""
    sb = result["stop_bang"]
    lines = [f"Overall: {RECOMMENDATION_TEXT[result['recommendation']]}",
             f"STOP-BANG score {sb['score']}/8 - {RISK_TEXT[sb['risk']]}",
             f"Insomnia check - {INSOMNIA_TEXT[result['insomnia']]}"]
    lines += [f"Warning sign - {FLAG_TEXT[f]}" for f in result["red_flags"]]
    return lines
