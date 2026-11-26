"""SleepSense REST API (FastAPI).

Start from the project root:
    uvicorn backend.app.main:app --reload

The API is under /api, the interactive docs are at /docs, and the frontend
(the files in /frontend) is served at /.
"""
import io
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.app import database
from backend.app.ai_consultant import get_ai_consultation
from backend.app.insights import compute_insights
from backend.app.report import build_report
from backend.app.schemas import (
    AIConsultationRequest,
    AIConsultationResponse,
    DiaryCreate,
    PersonInput,
    ReportRequest,
    ScreeningAnswers,
)
from ml.predictor import Predictor
from ml.preprocess import BMI_CATEGORIES, FEATURES, GENDERS, TARGET, clean_dataframe
from ml.scoring import DISORDER_INFO, health_tips, sleep_score
from ml.screening import screen

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT / "frontend"
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_BATCH_ROWS = 5000

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["predictor"] = Predictor()  # fails fast if the model hasn't been trained
    state["insights"] = compute_insights()
    database.init_db()
    yield
    state.clear()


app = FastAPI(
    title="SleepSense API",
    description="Machine-learning based sleep disorder prediction with explainable AI.",
    version="1.0.0",
    lifespan=lifespan,
)
# Allows the frontend to also be opened from a different dev server/port
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def predictor() -> Predictor:
    return state["predictor"]


def analyse(person: PersonInput, explain: bool = True) -> dict:
    """The complete pipeline for one person: ML prediction + SHAP + score + tips."""
    X = person.to_frame()
    result = predictor().predict(X)[0]
    features = person.to_features()
    result["description"] = DISORDER_INFO[result["prediction"]]
    result["score"] = sleep_score(features)
    result["tips"] = health_tips(features, result["prediction"])
    result["reliability"] = predictor().reliability(X)
    # The ML model and the rule-based score can disagree; say so instead of hiding it.
    result["note"] = None
    if result["prediction"] == "None" and result["score"]["score"] < 50:
        result["note"] = ("The model found no disorder pattern, but your Sleep Score is poor. "
                          "In the training data insomnia mostly appears together with high BMI and "
                          "blood pressure, so poor sleep alone may be missed. Take the tips below seriously.")
    if explain:
        result["explanation"] = predictor().explain(X, result["prediction"])
    return result


# ---------------- Info ----------------
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/meta")
def meta():
    m = predictor().metrics
    return {
        "options": {"gender": GENDERS, "bmi": BMI_CATEGORIES},
        "model": {
            "name": m["best_model"],
            "test_accuracy": m["test"]["accuracy"],
            "test_f1_macro": m["test"]["f1_macro"],
            "trained_at": m["trained_at"],
        },
    }


@app.get("/api/model")
def model_info():
    return predictor().metrics


@app.get("/api/download/docx")
def download_docx_report():
    docx_path = ROOT / "reports" / "SleepSense_Project_Report.docx"
    if not docx_path.exists():
        raise HTTPException(404, "Report not found")
    return FileResponse(
        path=docx_path,
        filename="SleepSense_Project_Report.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.get("/api/download/presentation")
def download_presentation():
    pptx_path = ROOT / "reports" / "SleepSense_Presentation.pptx"
    if not pptx_path.exists():
        raise HTTPException(404, "Presentation not found")
    return FileResponse(
        path=pptx_path,
        filename="SleepSense_Presentation.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )


@app.get("/api/insights")
def insights():
    return state["insights"]


# ---------------- Prediction ----------------
@app.post("/api/predict")
def predict(person: PersonInput, explain: bool = Query(True)):
    return analyse(person, explain)


@app.post("/api/screening")
def screening(answers: ScreeningAnswers):
    """Doctor screening: STOP-BANG (sleep apnea), insomnia criteria and red flags."""
    return screen(answers.model_dump())


@app.post("/api/report", response_class=Response)
def report(req: ReportRequest):
    result = analyse(req, explain=True)
    screening_result = screen(req.screening.model_dump()) if req.screening else None
    pdf = build_report(req.model_dump(exclude={"screening"}), result, screening_result)
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="SleepSense_Report.pdf"'},
    )


# ---------------- GenAI Sleep Doctor ----------------
@app.post("/api/ai-consultant", response_model=AIConsultationResponse)
def ai_consultant_endpoint(req: AIConsultationRequest):
    """GenAI Clinical Sleep Medicine & Circadian Doctor Consultation.
    Integrates free Google Gemini 1.5 Flash when API key is provided,
    or instant on-device clinical narrative synthesis with 0 cost.
    """
    patient_dict = req.person.to_features()
    explanation_list = req.explanation
    if not req.probabilities:
        analysis = analyse(req.person, explain=True)
        pred = analysis["prediction"]
        conf = analysis["confidence"]
        probs = analysis["probabilities"]
        explanation_list = analysis.get("explanation", {}).get("contributions", [])
    else:
        pred = req.prediction
        conf = req.confidence
        probs = req.probabilities
        if not explanation_list:
            analysis = analyse(req.person, explain=True)
            explanation_list = analysis.get("explanation", {}).get("contributions", [])

    return get_ai_consultation(
        patient=patient_dict,
        prediction=pred,
        confidence=conf,
        probabilities=probs,
        shap_contributions=explanation_list,
        user_query=req.user_query,
        language=req.language,
        api_key=req.api_key,
    )


@app.post("/api/predict/batch")
async def predict_batch(file: UploadFile = File(...)):
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large (max 2 MB).")
    try:
        raw = pd.read_csv(io.BytesIO(content))
    except Exception:
        raise HTTPException(400, "Could not read the file. Please upload a valid CSV.")
    if raw.empty:
        raise HTTPException(400, "The CSV file has no rows.")
    if len(raw) > MAX_BATCH_ROWS:
        raise HTTPException(400, f"Too many rows (max {MAX_BATCH_ROWS}).")
    try:
        df = clean_dataframe(raw)
    except ValueError as e:
        raise HTTPException(400, str(e))

    valid = df[FEATURES].notna().all(axis=1) & df["Gender"].isin(GENDERS) & df["BMI Category"].isin(BMI_CATEGORIES)

    rows = []
    preds = predictor().predict(df.loc[valid]) if valid.any() else []
    pred_iter = iter(preds)
    has_actual = TARGET in df.columns
    correct = 0
    for i in df.index:
        row = {"row": int(i) + 1}
        if not valid[i]:
            row["error"] = "Missing or invalid values"
        else:
            p = next(pred_iter)
            row.update(p)
            row["score"] = sleep_score(df.loc[i, FEATURES].to_dict())["score"]
            if has_actual:
                row["actual"] = df.loc[i, TARGET]
                correct += int(row["actual"] == p["prediction"])
        rows.append(row)

    counts = pd.Series([r["prediction"] for r in rows if "prediction" in r]).value_counts().to_dict()
    n_valid = int(valid.sum())
    return {
        "total": len(rows),
        "valid": n_valid,
        "invalid": len(rows) - n_valid,
        "counts": {k: int(v) for k, v in counts.items()},
        "accuracy": round(correct / n_valid, 4) if has_actual and n_valid else None,
        "rows": rows,
    }


# ---------------- Sleep diary ----------------
@app.get("/api/diary")
def diary_list():
    return database.list_entries()


@app.post("/api/diary", status_code=201)
def diary_add(entry: DiaryCreate):
    result = analyse(entry.person, explain=False)
    return database.add_entry(entry.entry_date.isoformat(), entry.note,
                              entry.person.model_dump(), result)


@app.delete("/api/diary/{entry_id}", status_code=204)
def diary_delete(entry_id: int):
    if not database.delete_entry(entry_id):
        raise HTTPException(404, "Entry not found")
    return Response(status_code=204)


# ---------------- Frontend ----------------
# Mounted last so /api/* and /docs take priority.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
