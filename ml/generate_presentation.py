"""
SleepSense Presentation — Redesigned with:
  • Clean WHITE/LIGHT PURPLE professional academic theme (not dark navy)
  • Gradient accent bars and color-coded section cards
  • Real app screenshots embedded on relevant slides
  • Clear readable font hierarchy
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path
import shutil

ROOT = Path(r"c:\Users\dell\OneDrive\Desktop\SleepSense\SleepSense")
FIG  = ROOT / "reports" / "figures"
SCR  = ROOT / "docs" / "screenshots"
OUT  = ROOT / "reports" / "SleepSense_Presentation.pptx"

# ── PALETTE ───────────────────────────────────────────────────────────────────
BG        = RGBColor(248, 249, 252)   # near-white page
HEADER_BG = RGBColor(79,  70, 229)   # indigo-600
HEADER_FG = RGBColor(255, 255, 255)
CARD1     = RGBColor(239, 246, 255)  # blue-50
CARD2     = RGBColor(240, 253, 244)  # green-50
CARD3     = RGBColor(254, 243, 199)  # amber-50
CARD4     = RGBColor(243, 232, 255)  # purple-50
ACCENT    = RGBColor(79,  70, 229)   # indigo
ACCENT2   = RGBColor(16, 185, 129)   # emerald
ACCENT3   = RGBColor(245, 158, 11)   # amber
ACCENT4   = RGBColor(139,  92, 246)  # violet
DARK      = RGBColor(17,  24, 39)    # almost black
MID       = RGBColor(55,  65, 81)    # gray-700
MUTED     = RGBColor(107, 114, 128)  # gray-500
WHITE     = RGBColor(255, 255, 255)
LINE_CLR  = RGBColor(199, 210, 254)  # indigo-200 border

W = Inches(13.333)
H = Inches(7.5)

def new_prs():
    p = Presentation()
    p.slide_width = W
    p.slide_height = H
    return p

def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])

def bg(slide, color=BG):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    s.fill.solid(); s.fill.fore_color.rgb = color; s.line.fill.background()

def rect(slide, l, t, w, h, fill, border=None, radius=True):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        l, t, w, h)
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if border:
        shp.line.color.rgb = border; shp.line.width = Pt(1.5)
    else:
        shp.line.fill.background()
    return shp

def tb(slide, l, t, w, h):
    return slide.shapes.add_textbox(l, t, w, h)

def run(para, text, size, bold=False, color=DARK, name="Calibri"):
    r = para.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = name
    return r

def p1(txb, text, size, bold=False, color=DARK, align=PP_ALIGN.LEFT, sp_before=0, sp_after=0, name="Calibri"):
    tf = txb.text_frame
    if not tf.paragraphs[0].text:
        p = tf.paragraphs[0]
    else:
        p = tf.text_frame.add_paragraph()
    p.alignment = align
    p.space_before = Pt(sp_before)
    p.space_after  = Pt(sp_after)
    run(p, text, size, bold, color, name)
    return p

def add_p(txb, text, size, bold=False, color=DARK, align=PP_ALIGN.LEFT, sp_before=4, name="Calibri"):
    tf = txb.text_frame
    p = tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(sp_before)
    run(p, text, size, bold, color, name)
    return p

def add_slide_header(slide, step_tag, title):
    """Indigo header bar across the top."""
    rect(slide, 0, 0, W, Inches(1.3), HEADER_BG, radius=False)
    t = tb(slide, Inches(0.5), Inches(0.08), Inches(12), Inches(0.3))
    p1(t, step_tag.upper(), 9, True, RGBColor(199,210,254), PP_ALIGN.LEFT)
    t2 = tb(slide, Inches(0.5), Inches(0.32), Inches(12.3), Inches(0.85))
    p1(t2, title, 23, True, WHITE, PP_ALIGN.LEFT, name="Calibri")

def card(slide, l, t, w, h, fill, border=LINE_CLR):
    return rect(slide, l, t, w, h, fill, border)

def add_pic(slide, path, l, t, w=None, h=None):
    path = Path(path)
    if not path.exists():
        return
    if w and h:
        slide.shapes.add_picture(str(path), l, t, w, h)
    elif w:
        slide.shapes.add_picture(str(path), l, t, width=w)
    elif h:
        slide.shapes.add_picture(str(path), l, t, height=h)

# =============================================================================
# BUILD
# =============================================================================
prs = new_prs()

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 1 · TITLE
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
# Full top gradient bar
rect(s, 0, 0, W, Inches(4.0), HEADER_BG, radius=False)
# Bottom strip
rect(s, 0, Inches(4.0), W, Inches(0.07), ACCENT2, radius=False)

t = tb(s, Inches(0.7), Inches(0.5), Inches(12), Inches(0.4))
p1(t, "SCHOOL OF ENGINEERING  •  JNU, NEW DELHI  •  B.TECH ECE MAJOR PROJECT", 10, True, RGBColor(199,210,254))

t2 = tb(s, Inches(0.7), Inches(0.95), Inches(11.5), Inches(1.2))
p1(t2, "SleepSense", 46, True, WHITE, name="Calibri")

t3 = tb(s, Inches(0.7), Inches(2.1), Inches(11.5), Inches(0.6))
p1(t3, "Explainable Sleep Disorder Prediction & Multilingual AI Health Specialist", 17, False, RGBColor(165,180,252))

t4 = tb(s, Inches(0.7), Inches(2.75), Inches(11.5), Inches(0.4))
p1(t4, "Kartik Rastogi (24/11/EC/049)   •   Ayush Maurya (24/11/EC/022)   •   Tushar (24/11/EC/013)", 13, True, RGBColor(224,231,255))

# 4 stat cards below the bar
stat_data = [
    ("3,740", "Patient Dataset", CARD1, ACCENT),
    ("95.59%", "Test Accuracy",  CARD2, ACCENT2),
    ("6 / 6",  "Sanity Checks",  CARD4, ACCENT4),
    ("100% Free","GenAI Doctor", CARD3, ACCENT3),
]
for i, (val, lbl, fill, ac) in enumerate(stat_data):
    cx = Inches(0.6 + i*3.2)
    card(s, cx, Inches(4.35), Inches(3.0), Inches(1.4), fill, ac)
    t = tb(s, cx+Inches(0.1), Inches(4.5), Inches(2.8), Inches(0.6))
    p1(t, val, 26, True, ac, PP_ALIGN.CENTER)
    t2 = tb(s, cx+Inches(0.1), Inches(5.05), Inches(2.8), Inches(0.4))
    p1(t2, lbl, 11, False, MID, PP_ALIGN.CENTER)

t5 = tb(s, Inches(0.7), Inches(6.1), Inches(12), Inches(0.4))
p1(t5, "Department of Electronics & Communication Engineering  |  Jawaharlal Nehru University, New Delhi", 10, False, MUTED)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 2 · PROBLEM
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 1 • The Problem", "Sleep Disorders Are Common, Costly & Mostly Undetected")

prob = [
    ("💸 Diagnosis is Too Expensive", CARD3, ACCENT3,
     ["Hospital sleep test (Polysomnography / PSG) costs ₹20,000–₹60,000 per night.",
      "Requires 30+ physical wires and electrodes, disrupting natural sleep patterns.",
      "Only available in a handful of sleep labs across India — not accessible to most."]),
    ("🕵️ Vast Undiagnosed Population", CARD4, ACCENT4,
     ["Over 80% of Obstructive Sleep Apnea cases remain completely undetected.",
      "Chronic Insomnia affects 1 in every 3 adults, hurting productivity and mood.",
      "Public hospital waitlists: 3 to 6 months just to get a sleep study appointment."]),
    ("❤️ Serious Long-Term Health Risks", CARD1, ACCENT,
     ["Untreated sleep apnea repeatedly cuts oxygen supply during the night.",
      "Creates 2×–4× higher risk of heart attacks, strokes & resistant hypertension.",
      "Most people dismiss snoring as harmless — a costly and dangerous mistake."]),
]

for i, (title, fill, ac, bullets) in enumerate(prob):
    cx = Inches(0.6 + i*4.25)
    card(s, cx, Inches(1.5), Inches(4.05), Inches(5.6), fill, ac)
    t = tb(s, cx+Inches(0.2), Inches(1.65), Inches(3.65), Inches(0.55))
    p1(t, title, 13.5, True, ac)
    t2 = tb(s, cx+Inches(0.2), Inches(2.25), Inches(3.65), Inches(4.5))
    t2.text_frame.word_wrap = True
    for b in bullets:
        add_p(t2, f"→  {b}", 10.5, False, MID, sp_before=6)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 3 · SOLUTION
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 2 • Our Solution", "SleepSense: Smart, Free & Explainable AI Sleep Triage")

sol = [
    ("📱 No Hospital Visit Needed", CARD2, ACCENT2,
     "Uses everyday biometrics anyone already knows:\nSleep Duration, Quality (1-10), Blood Pressure, Heart Rate, Daily Steps, BMI.\nInstant 3-class triage: Normal · Insomnia · Sleep Apnea."),
    ("🔍 Explains WHY (Not Just What)", CARD4, ACCENT4,
     "Most AI is a 'black box' — SleepSense is different.\nMathematical SHAP values tell patients exactly which biometric (e.g. low sleep duration or high BP) raised their disorder risk and by how much."),
    ("🤖 AI Doctor — Hindi & English", CARD3, ACCENT3,
     "Google Gemini 2.5 Flash gives personalized 24-hour circadian prescriptions.\nAuto-detects language: asks in Hindi → replies in Hindi.\n100% Free offline backup engine works with no internet or API key."),
]

for i, (title, fill, ac, body) in enumerate(sol):
    cx = Inches(0.6 + i*4.25)
    card(s, cx, Inches(1.5), Inches(4.05), Inches(5.6), fill, ac)
    t = tb(s, cx+Inches(0.2), Inches(1.65), Inches(3.65), Inches(0.55))
    p1(t, title, 13.5, True, ac)
    t2 = tb(s, cx+Inches(0.2), Inches(2.25), Inches(3.65), Inches(4.5))
    t2.text_frame.word_wrap = True
    for line in body.split("\n"):
        add_p(t2, line, 10.5, False, MID, sp_before=6)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 4 · TECH STACK
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 3 • Technology Used", "Full-Stack Technology Stack Powering SleepSense")

tech = [
    ("Python 3.12", "Core programming runtime for data processing, ML, and API.", CARD1, ACCENT),
    ("Scikit-Learn", "ML Pipelines, StandardScaler, Soft Voting Ensemble, Cross-Validation.", CARD1, ACCENT),
    ("FastAPI & Uvicorn", "High-speed asynchronous Python REST API backend with auto Swagger docs.", CARD2, ACCENT2),
    ("SHAP Library", "Permutation-based Shapley values for mathematical model explanations.", CARD4, ACCENT4),
    ("Google Gemini 2.5 Flash", "Multilingual Generative AI consultant — clinical prescriptions in Hindi & English.", CARD3, ACCENT3),
    ("Vanilla JS + Chart.js", "Zero-build-step frontend, <300 KB total — fast and lightweight.", CARD2, ACCENT2),
    ("SQLite + fpdf2", "Local sleep diary storage and instant vector PDF clinical report generation.", CARD3, ACCENT3),
    ("Pytest + HTTPX", "31 automated unit tests for 100% verified API and model reliability.", CARD4, ACCENT4),
]

for i, (name, desc, fill, ac) in enumerate(tech):
    col = i % 2; row = i // 2
    cx = Inches(0.6 + col*6.4)
    cy = Inches(1.5 + row*1.42)
    card(s, cx, cy, Inches(6.1), Inches(1.28), fill, ac)
    t = tb(s, cx+Inches(0.2), cy+Inches(0.1), Inches(5.7), Inches(0.45))
    p1(t, name, 13, True, ac)
    t2 = tb(s, cx+Inches(0.2), cy+Inches(0.52), Inches(5.7), Inches(0.6))
    t2.text_frame.word_wrap = True
    p1(t2, desc, 10, False, MID)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 5 · DATASET + CHART
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 4 • Dataset", "3,740 Clinical Records — CDC NHANES Grounded")

# Left text
card(s, Inches(0.6), Inches(1.5), Inches(6.4), Inches(5.6), CARD1, ACCENT)
t = tb(s, Inches(0.8), Inches(1.65), Inches(6.0), Inches(0.5))
p1(t, "Three Diagnostic Classes", 14, True, ACCENT)

classes = [
    ("None (Normal Sleep)", "2,057 patients — 55.0%",
     "7–8.5 hrs sleep, normal BP (<120/80), low stress, good quality score."),
    ("Chronic Insomnia", "860 patients — 23.0%",
     "Sleep <5.5 hrs, high stress (6-9/10), poor quality, repeated night waking."),
    ("Obstructive Sleep Apnea", "823 patients — 22.0%",
     "Overweight/Obese BMI, elevated blood pressure (Stage 1–2 hypertension), fragmented sleep."),
]
t2 = tb(s, Inches(0.8), Inches(2.2), Inches(6.0), Inches(4.6))
t2.text_frame.word_wrap = True
for cls, cnt, desc in classes:
    add_p(t2, cls, 12, True, ACCENT, sp_before=10)
    add_p(t2, cnt, 10.5, True, ACCENT2, sp_before=1)
    add_p(t2, desc, 9.5, False, MID, sp_before=2)

# Right: Real chart image
card(s, Inches(7.2), Inches(1.5), Inches(5.5), Inches(5.6), CARD4, ACCENT4)
add_pic(s, FIG / "01_class_distribution.png", Inches(7.35), Inches(1.65), w=Inches(5.2))
t3 = tb(s, Inches(7.35), Inches(6.6), Inches(5.2), Inches(0.35))
p1(t3, "Fig: Patient class distribution across 3,740 clinical records.", 9, False, MUTED, PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 6 · ML MODEL + CONFUSION MATRIX
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 5 • Machine Learning", "Soft Voting Ensemble — 95.59% Accuracy on 748 Test Patients")

# Left: results text
card(s, Inches(0.6), Inches(1.5), Inches(6.4), Inches(5.6), CARD2, ACCENT2)
t = tb(s, Inches(0.8), Inches(1.65), Inches(6.0), Inches(0.5))
p1(t, "Champion Model: Soft Voting (Logistic Regression + Random Forest)", 13, True, ACCENT2)

results = [
    ("Why Soft Voting?",
     "LR handles smooth lifestyle gradients (sleep hours, steps).\nRF captures non-linear cutoffs (BP > 130, BMI > 28).\nCombining both gives calibrated, stable predictions."),
    ("Test Accuracy: 95.59%  |  Macro F1: 0.9355", ""),
    ("None (Healthy):   99.8% F1 — 412/412 correct (zero false alarms)", ""),
    ("Chronic Insomnia: 90.9% F1 — 154/172 detected", ""),
    ("Sleep Apnea:      90.0% F1 — 149/164 detected", ""),
    ("6/6 Clinical Sanity Checks Passed",
     "Healthy patient → never flagged as disordered.\nObese + high BP → always flags Apnea, never Insomnia."),
]

t2 = tb(s, Inches(0.8), Inches(2.2), Inches(6.0), Inches(4.6))
t2.text_frame.word_wrap = True
for heading, body in results:
    bold_color = ACCENT2 if "%" in heading or "Sanity" in heading or "Why" in heading else DARK
    add_p(t2, heading, 11.5, True, bold_color, sp_before=8)
    if body:
        for line in body.split("\n"):
            add_p(t2, f"  {line}", 9.5, False, MID, sp_before=2)

# Right: confusion matrix
card(s, Inches(7.2), Inches(1.5), Inches(5.5), Inches(5.6), CARD3, ACCENT3)
add_pic(s, FIG / "08_confusion_matrix.png", Inches(7.35), Inches(1.65), w=Inches(5.2))
t3 = tb(s, Inches(7.35), Inches(6.6), Inches(5.2), Inches(0.35))
p1(t3, "Fig: Test confusion matrix on 748 held-out unseen patients.", 9, False, MUTED, PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 7 · APP FEATURES + SCREENSHOTS
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 6 • Application Features", "Key Features of the SleepSense Web Application")

features = [
    ("Real-Time What-If Simulation",
     "Move sliders to see instant risk changes (<20ms).\nShows how sleeping 1.5 hrs more reduces disorder risk.",
     SCR / "whatif.png", CARD1, ACCENT),
    ("Clinical Screening Questionnaires",
     "STOP-BANG for Sleep Apnea + DSM-5 for Insomnia.\nGenerates combined clinical risk score with red flags.",
     SCR / "check.png", CARD2, ACCENT2),
    ("Sleep Diary + PDF Export",
     "Daily sleep logging in local SQLite database.\nOne-click generates a formal PDF medical summary.",
     SCR / "diary.png", CARD4, ACCENT4),
    ("Batch CSV Screening",
     "Upload CSV with up to 1,000 patients.\nInstant automated triage and health scores for all.",
     SCR / "batch.png", CARD3, ACCENT3),
]

for i, (title, desc, img, fill, ac) in enumerate(features):
    col = i % 2; row = i // 2
    cx = Inches(0.6 + col*6.4)
    cy = Inches(1.5 + row*2.75)
    card(s, cx, cy, Inches(6.1), Inches(2.6), fill, ac)
    # Screenshot
    add_pic(s, img, cx+Inches(0.15), cy+Inches(0.15), h=Inches(2.3))
    # Text right of screenshot
    t = tb(s, cx+Inches(2.4), cy+Inches(0.15), Inches(3.55), Inches(0.5))
    p1(t, title, 12.5, True, ac)
    t2 = tb(s, cx+Inches(2.4), cy+Inches(0.65), Inches(3.55), Inches(1.7))
    t2.text_frame.word_wrap = True
    for line in desc.split("\n"):
        add_p(t2, f"→  {line}", 9.5, False, MID, sp_before=5)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 8 · GENAI DOCTOR + UI SCREENSHOT
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 7 • AI Doctor", "Dr. SleepSense — Multilingual Generative AI Sleep Specialist")

# Left text
card(s, Inches(0.6), Inches(1.5), Inches(6.4), Inches(5.6), CARD4, ACCENT4)
t = tb(s, Inches(0.8), Inches(1.65), Inches(6.0), Inches(0.5))
p1(t, "Dual-Engine Architecture", 14, True, ACCENT4)

genai_pts = [
    ("Primary: Google Gemini 2.5 Flash",
     "Official google-genai SDK.\nSub-1.5 second personalized clinical advice."),
    ("Offline Backup (100% Free)",
     "Built-in on-device clinical engine.\nWorks with zero internet and no API key."),
    ("Auto Language Detection",
     "Query in Hindi/Hinglish → replies in Hindi.\nQuery in English → replies in English."),
    ("24-Hour Circadian Prescription",
     "Morning: sunlight + hydration cues.\nAfternoon: 12 PM caffeine cutoff.\nEvening: blue light restriction 2h before bed.\nBedtime: 20-min stimulus control rule."),
]
t2 = tb(s, Inches(0.8), Inches(2.2), Inches(6.0), Inches(4.6))
t2.text_frame.word_wrap = True
for heading, body in genai_pts:
    add_p(t2, heading, 12, True, ACCENT4, sp_before=10)
    for line in body.split("\n"):
        add_p(t2, f"  → {line}", 10, False, MID, sp_before=2)

# Right: insights UI screenshot
card(s, Inches(7.2), Inches(1.5), Inches(5.5), Inches(5.6), CARD2, ACCENT2)
add_pic(s, SCR / "insights.png", Inches(7.35), Inches(1.65), w=Inches(5.2))
t3 = tb(s, Inches(7.35), Inches(6.6), Inches(5.2), Inches(0.35))
p1(t3, "Fig: SleepSense web app — Data Insights & AI Consultation interface.", 9, False, MUTED, PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 9 · CONCLUSION
# ─────────────────────────────────────────────────────────────────────────────
s = blank(prs); bg(s)
add_slide_header(s, "Step 8 • Conclusion", "Summary & Future Scope")

# Left: achievements
card(s, Inches(0.6), Inches(1.5), Inches(6.0), Inches(5.6), CARD2, ACCENT2)
t = tb(s, Inches(0.8), Inches(1.65), Inches(5.6), Inches(0.5))
p1(t, "✅ What We Achieved", 15, True, ACCENT2)
ach = [
    ("95.59% Accuracy", "Soft Voting Ensemble on 3,740 CDC NHANES records."),
    ("Full Explainability", "SHAP values explain every prediction — not a black box."),
    ("Multilingual GenAI", "Hindi + English circadian prescriptions; 100% free offline."),
    ("Clinical Validity", "6/6 medical sanity checks + 31/31 unit tests passed."),
    ("Zero Cost Deployment", "Runs in <150 MB RAM on any laptop. No GPU needed."),
]
t2 = tb(s, Inches(0.8), Inches(2.2), Inches(5.6), Inches(4.5))
t2.text_frame.word_wrap = True
for h, d in ach:
    add_p(t2, f"◆  {h}", 12, True, ACCENT2, sp_before=9)
    add_p(t2, f"    {d}", 10, False, MID, sp_before=2)

# Right: future
card(s, Inches(6.9), Inches(1.5), Inches(5.8), Inches(5.6), CARD3, ACCENT3)
t3 = tb(s, Inches(7.1), Inches(1.65), Inches(5.4), Inches(0.5))
p1(t3, "🚀 Future Scope", 15, True, ACCENT3)
fut = [
    ("Wearable API Sync",
     "Fitbit & Apple HealthKit integration for automatic passive biometric streaming."),
    ("Acoustic Snore AI",
     "Mobile microphone + CNN deep learning to classify snore severity in real time."),
    ("Hospital PSG Validation",
     "Clinical trial comparing SleepSense predictions with 16-channel gold-standard Polysomnography."),
]
t4 = tb(s, Inches(7.1), Inches(2.2), Inches(5.4), Inches(4.5))
t4.text_frame.word_wrap = True
for h, d in fut:
    add_p(t4, f"🔵  {h}", 12.5, True, ACCENT3, sp_before=10)
    add_p(t4, f"    {d}", 10, False, MID, sp_before=2)

# Thank you bar
rect(s, 0, Inches(7.1), W, Inches(0.4), HEADER_BG, radius=False)
t5 = tb(s, Inches(0.5), Inches(7.11), Inches(12.3), Inches(0.35))
p1(t5, "Thank You!   Questions & Discussion   |   Kartik Rastogi • Ayush Maurya • Tushar   |   JNU School of Engineering", 11, True, WHITE, PP_ALIGN.CENTER)

# =============================================================================
# SAVE
# =============================================================================
prs.save(OUT)
shutil.copy(OUT, ROOT / "SleepSense_Presentation.pptx")
shutil.copy(OUT, ROOT / "frontend" / "SleepSense_Presentation.pptx")
print(f"Saved {OUT}  ({OUT.stat().st_size:,} bytes,  {len(prs.slides)} slides)")
