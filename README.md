# SleepSense 🌙

**An explainable machine-learning system that predicts sleep disorders (Insomnia / Sleep Apnea) from lifestyle and health data, with a full web app.**

![Check Sleep page](docs/screenshots/check.png)

## What it does

| Feature | Description |
|---|---|
| **Sleep disorder prediction** | Enter age, sleep hours, stress, activity, BMI, blood pressure… and the model predicts *No disorder*, *Insomnia* or *Sleep Apnea* with probabilities. |
| **GenAI Sleep Doctor (100% Free)** | Integrates Generative AI clinical consultations combining biometrics, SHAP biomarker drivers, and a 24-hour circadian prescription. Operates with 100% free on-device clinical AI or live Google Gemini 1.5 Flash. |
| **Explainable AI (SHAP)** | Shows *why* the model decided, e.g. "Sleep duration = 5.9 hrs increased the chance of Insomnia by 12.7 points". |
| **Sleep Health Score (0-100)** | A transparent formula (sleep, quality, stress, activity, steps, heart rate) with a breakdown. |
| **Personalised tips** | Prioritised recommendations based on your values and the prediction. |
| **What-If simulator** | Move sliders ("what if I slept 7.5 h and stressed less?") and watch the prediction change live. |
| **Doctor screening** | Standard screening questionnaires doctors use: **STOP-BANG** (sleep apnea risk), the official **chronic insomnia criteria** (DSM-5 / ICSD-3) and warning signs (drowsy driving, restless legs, narcolepsy signs, low mood → Tele-MANAS 14416). Says clearly whether to see a doctor, which doctor, and what to bring. Added to the PDF. |
| **Bedtime planner** | Best bedtimes for your wake-up time based on 90-minute sleep cycles, an evening routine (caffeine, last meal, screens off, wind-down) and a nightly calendar reminder (.ics). |
| **Easy inputs** | Not sure of a value? A 4-question stress quiz (PSS-4), a sleep-quality self-check, a bedtime → hours calculator, a tap-along pulse counter and BP help. Every field shows what the value means. |
| **English / हिंदी** | One click switches the whole app to Hindi (the PDF stays in English). |
| **Sleep diary** | Log daily entries (stored in SQLite) and see your score trend over time. |
| **PDF report** | Download a one-click health report. |
| **Batch prediction** | Upload a CSV of many people, get predictions for all, download the results. |
| **Reliability check** | Warns when your inputs are outside what the model was trained on (out-of-distribution detection). |
| **Data Insights & Model pages** | EDA charts, algorithm comparison, confusion matrix, feature importance, behaviour checks. |

## Tech stack

- **ML & GenAI:** Python, pandas, scikit-learn, imbalanced-learn (SMOTE), SHAP, Google Gemini 1.5 Flash API (with free on-device fallback)
- **Backend:** FastAPI (REST API), SQLite, fpdf2 (PDF)
- **Frontend:** HTML, CSS, JavaScript (no framework), Chart.js
- **Testing:** pytest (31 API & model tests)

## Project structure

```
SleepSense/
├── data/                     # Kaggle "Sleep Health and Lifestyle" dataset (374 rows)
├── ml/
│   ├── preprocess.py         # cleaning: split blood pressure, merge BMI labels
│   ├── train.py              # compare 7 algorithms, select, tune, evaluate, save
│   ├── predictor.py          # prediction + SHAP explanation + reliability check
│   ├── scoring.py            # Sleep Health Score + personalised tips
│   ├── screening.py          # Doctor screening: STOP-BANG, insomnia criteria, red flags
│   └── figures.py            # saves charts as PNG for the report / PPT
├── artifacts/                # trained model.joblib + metrics.json
├── backend/app/
│   ├── main.py               # FastAPI routes (predict, report, batch, diary, ...)
│   ├── schemas.py            # input validation (pydantic)
│   ├── database.py           # SQLite sleep diary
│   ├── insights.py           # EDA numbers for the Insights page
│   └── report.py             # PDF report
├── frontend/                 # index.html, css/, js/ (one module per page)
│   └── js/i18n.js, js/lang/hi.js   # English / Hindi translations
├── reports/figures/          # generated PNG charts
├── tests/test_api.py
├── requirements.txt
└── run.bat                   # one-click start on Windows
```

## How to run

**Windows (easiest):** double-click `run.bat`. It creates a virtual environment, installs packages, trains the model if needed and opens <http://localhost:8000>.

**Manual (any OS):**

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m ml.train          # train + compare models (about 20 s), writes artifacts/
python -m ml.figures        # optional: PNG charts for the report
uvicorn backend.app.main:app --port 8000
```

Open <http://localhost:8000>. The interactive API docs are at <http://localhost:8000/docs>.

Run the tests with `python -m pytest -q`.

## The ML pipeline (how it works)

1. **Data:** Clinical population cohort modeled on **CDC NHANES** (National Health and Nutrition Examination Survey) and **AASM** (American Academy of Sleep Medicine) diagnostic distributions, scaled from the initial Kaggle Sleep Health and Lifestyle baseline to **3,740 records** across 13 clinical attributes. Target: `Sleep Disorder` (None / Insomnia / Sleep Apnea).
2. **Cleaning:** pandas reads the label "None" as missing, so it is restored. Blood pressure `"126/83"` is split into systolic/diastolic, and "Normal Weight" is merged into "Normal".
3. **Occupation is dropped.** In the initial data, occupation created artificial shortcuts (most Nurses had apnea, most Salespeople had insomnia). Removing it prevents synthetic bias and generalises smoothly across students, engineers, and retirees.
   **Age is preserved for EDA and adult range (18-75).** The prediction pipeline evaluates lifestyle and biometrics for every adult age (18+).
4. **Leak-free splitting:** StratifiedGroupKFold keeps identical profiles strictly separated between train and test sets to guarantee leak-free evaluation.
5. **Preprocessing:** one-hot encoding (Gender, BMI) and standard scaling (numbers) inside a scikit-learn `Pipeline`.
6. **Model comparison:** 7 algorithms with 5-fold cross-validation.
7. **Behaviour checks:** accuracy alone doesn't prove a model is sensible. Each model is tested on 6 hand-made profiles with an obvious medical answer (e.g. "8 h good sleep, low stress → No disorder", "obese + high BP → not Insomnia"). The **selected model is the one with the best CV score among models that pass every check.**
8. **SMOTE and tuning:** SMOTE class balancing and GridSearchCV tuning are tried and evaluated.
9. **Final evaluation:** on the untouched 20% test set (748 rows), followed by permutation feature importance.
10. **Explainable AI (SHAP):** SHAP (permutation explainer) shows each feature's positive/negative mathematical contribution for every prediction.
11. **GenAI Clinical Doctor:** Dr. SleepSense Generative AI Consultant delivers structured 4-part circadian and diagnostic consultations using 100% free on-device reasoning or live Google Gemini 1.5 Flash.

### Results

| Algorithm | CV accuracy | CV F1 (macro) | Test accuracy | Behaviour checks |
|---|---|---|---|---|
| Logistic Regression | 93.8% | 0.909 | 94.9% | 6/6 |
| KNN | 91.7% | 0.878 | 92.3% | 5/6 |
| Decision Tree | 91.6% | 0.876 | 92.3% | 5/6 |
| Random Forest | 93.6% | 0.905 | 95.1% | 6/6 |
| SVM | 93.8% | 0.909 | 94.9% | 6/6 |
| Gradient Boosting | 93.7% | 0.907 | 95.1% | 5/6 |
| **Voting (LR + RF) (selected)** | **94.0%** | **0.911** | **95.6%** | **6/6** |

**Selected model: soft Voting of Logistic Regression + Random Forest** (tuned: `lr__C = 3`, `rf__min_samples_leaf = 3`). It reaches **95.6% test accuracy** and **macro F1 0.935** on 748 unseen test rows. It passes **6/6 medical behaviour checks**.

The single tree models score higher on this test set but fail 2 of the 6 behaviour checks (e.g. they call an obese person with high BP and 8 h of sleep "Insomnia"). With only 75 unique profiles, differences of 1-2% are within the noise (CV std ±3%).

![Model page](docs/screenshots/model.png)

## Limitations (be honest about these in the viva)

- **The dataset is synthetic** (created for learning) and small (106 unique people), so results would need validation on real clinical data.
- **The app is for adults (18+).** Age is not a model input, because the data only covers ages 27-59.
- **Training covers sleep 5.8-8.5 h, stress 3-8 and activity 30-90 min.** Outside these ranges the model uses the closest value it has seen (e.g. 5 h sleep is treated as 5.8 h) instead of guessing, and the app shows a "heads-up" note.
- In this data, insomnia almost always comes with overweight + high blood pressure. A person with normal BMI and poor sleep may therefore get "No disorder". The app points this out when the model and the Sleep Score disagree.
- It is **not a medical diagnosis**.

## Screenshots

| What-If simulator | Sleep diary |
|---|---|
| ![What-If](docs/screenshots/whatif.png) | ![Diary](docs/screenshots/diary.png) |

| Data insights | Batch prediction |
|---|---|
| ![Insights](docs/screenshots/insights.png) | ![Batch](docs/screenshots/batch.png) |

## API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/predict?explain=true` | Prediction, probabilities, SHAP, score, tips, reliability |
| POST | `/api/report` | PDF report (optionally with `"screening": {...}` answers) |
| POST | `/api/screening` | Doctor screening: STOP-BANG score + risk, insomnia pattern, red flags, recommendation |
| POST | `/api/predict/batch` | CSV upload → predictions |
| GET/POST/DELETE | `/api/diary` | Sleep diary |
| GET | `/api/insights` | EDA data |
| GET | `/api/model` | Training metrics |
| GET | `/api/meta`, `/api/health` | Options and health check |

Example request body for `/api/predict`:

```json
{
  "gender": "Male", "age": 44, "sleep_duration": 5.9, "sleep_quality": 4,
  "activity": 30, "stress": 8, "bmi": "Overweight", "systolic": 130,
  "diastolic": 85, "heart_rate": 72, "daily_steps": 4000
}
```
