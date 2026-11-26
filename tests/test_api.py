"""API tests. Run with:  python -m pytest -q"""
import os
import tempfile
from pathlib import Path

os.environ["SLEEPSENSE_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import app  # noqa: E402
from ml.preprocess import DATA_PATH  # noqa: E402
from ml.scoring import sleep_score  # noqa: E402

HEALTHY = {
    "gender": "Female", "age": 30, "sleep_duration": 8.0,
    "sleep_quality": 9, "activity": 75, "stress": 3, "bmi": "Normal",
    "systolic": 115, "diastolic": 75, "heart_rate": 65, "daily_steps": 9000,
}
RISKY = {
    "gender": "Male", "age": 50, "sleep_duration": 5.9,
    "sleep_quality": 4, "activity": 30, "stress": 8, "bmi": "Obese",
    "systolic": 140, "diastolic": 95, "heart_rate": 85, "daily_steps": 3000,
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_meta(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    meta = client.get("/api/meta").json()
    assert meta["options"]["bmi"] == ["Normal", "Overweight", "Obese"]
    assert 0 < meta["model"]["test_accuracy"] <= 1


def test_predict_healthy(client):
    r = client.post("/api/predict", json=HEALTHY).json()
    assert r["prediction"] == "None"
    assert abs(sum(r["probabilities"].values()) - 1) < 0.01
    assert r["score"]["score"] >= 80
    exp = r["explanation"]
    # SHAP property: base value + contributions = predicted probability
    total = exp["base_value"] + sum(c["impact"] for c in exp["contributions"])
    assert abs(total - r["probabilities"][exp["target_class"]]) < 0.01


def test_predict_risky(client):
    r = client.post("/api/predict?explain=false", json=RISKY).json()
    assert r["prediction"] in ("Insomnia", "Sleep Apnea")
    assert "explanation" not in r
    assert r["score"]["score"] < 50
    assert any(t["priority"] == "high" for t in r["tips"])


def test_extra_fields_are_ignored(client):
    # e.g. an old saved profile that still has an occupation field
    r = client.post("/api/predict", json={**HEALTHY, "occupation": "Student"})
    assert r.status_code == 200


@pytest.mark.parametrize("bad", [
    {"stress": 11}, {"sleep_duration": -1}, {"bmi": "Thin"}, {"age": 17},
    {"systolic": 80, "diastolic": 90},
])
def test_validation(client, bad):
    assert client.post("/api/predict", json={**HEALTHY, **bad}).status_code == 422


def test_out_of_range_input_is_flagged(client):
    student = {**HEALTHY, "age": 21, "sleep_duration": 3.0, "sleep_quality": 4, "stress": 8}
    r = client.post("/api/predict?explain=false", json=student).json()
    assert r["reliability"]["level"] == "low"
    assert any("Sleep duration" in w for w in r["reliability"]["warnings"])
    typical = client.post("/api/predict?explain=false", json=RISKY).json()
    assert typical["reliability"]["level"] == "normal"


def test_any_adult_age_is_supported(client):
    # Age is not a model feature (the data only has ages 27-59), so an 18-year-old
    # gets the same prediction as a 45-year-old with the same habits, and no warning.
    results = [client.post("/api/predict", json={**HEALTHY, "age": a}).json() for a in (18, 21, 45, 80)]
    assert all(r["probabilities"] == results[0]["probabilities"] for r in results)
    assert all(r["reliability"]["level"] == "normal" for r in results)
    assert all(c["feature"] != "Age" for c in results[0]["explanation"]["contributions"])


def test_out_of_range_values_are_clipped_not_extrapolated(client):
    # Values below the minimum training threshold are clipped to the nearest observed value
    from ml.predictor import Predictor
    min_sleep = Predictor()._ranges["Sleep Duration"][0]
    short = client.post("/api/predict", json={**RISKY, "sleep_duration": 2.5}).json()
    shortest_known = client.post("/api/predict", json={**RISKY, "sleep_duration": min_sleep}).json()
    assert short["probabilities"] == shortest_known["probabilities"]
    adj = {a["feature"]: a for a in short["reliability"]["adjusted"]}
    assert adj["Sleep Duration"]["used"] == min_sleep
    sd = next(c for c in short["explanation"]["contributions"] if c["feature"] == "Sleep Duration")
    assert sd["value"] == 2.5 and sd["model_value"] == min_sleep


def test_neighbour_agreement_is_reported(client):
    r = client.post("/api/predict?explain=false", json=HEALTHY).json()
    if "neighbors" in r:  # only for KNN models
        nb = r["neighbors"]
        assert 0 < nb["agree"] <= nb["total"]
        assert abs(nb["agree"] / nb["total"] - r["confidence"]) < 1e-6


def test_report_pdf(client):
    r = client.post("/api/report", json=RISKY)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content[:4] == b"%PDF"


def test_report_pdf_with_screening(client):
    body = {**RISKY, "screening": {"snoring": True, "tired": True, "male": True}}
    r = client.post("/api/report", json=body)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


@pytest.mark.parametrize("answers, risk, rec", [
    ({}, "low", "none"),
    # 3 points -> intermediate
    ({"snoring": True, "age_over_50": True, "neck_over_40": False, "bmi_over_35": True}, "intermediate", "discuss"),
    # 5+ points -> high
    ({"snoring": True, "tired": True, "observed": True, "pressure": True, "age_over_50": True}, "high", "see_doctor"),
    # 2 of S,T,O,P + male -> high even with only 3 points
    ({"snoring": True, "observed": True, "male": True}, "high", "see_doctor"),
])
def test_screening_stop_bang(client, answers, risk, rec):
    r = client.post("/api/screening", json=answers).json()
    assert r["stop_bang"]["risk"] == risk
    assert r["recommendation"] == rec


@pytest.mark.parametrize("answers, pattern", [
    ({"insomnia_symptoms": True, "nights_3_plus": True, "months_3_plus": True, "daytime_impact": True}, "chronic"),
    ({"insomnia_symptoms": True, "nights_3_plus": True, "daytime_impact": True}, "short_term"),
    ({"insomnia_symptoms": True, "daytime_impact": True, "enough_opportunity": False}, "no_opportunity"),
    ({"insomnia_symptoms": True}, "none"),
])
def test_screening_insomnia(client, answers, pattern):
    assert client.post("/api/screening", json=answers).json()["insomnia"] == pattern


def test_screening_red_flags_are_urgent(client):
    r = client.post("/api/screening", json={"drowsy_driving": True}).json()
    assert r["recommendation"] == "urgent" and r["red_flags"] == ["drowsy_driving"]
    r = client.post("/api/screening", json={"restless_legs": True}).json()
    assert r["recommendation"] == "see_doctor"


def test_batch_with_dataset(client):
    with open(DATA_PATH, "rb") as f:
        r = client.post("/api/predict/batch", files={"file": ("data.csv", f, "text/csv")})
    body = r.json()
    assert r.status_code == 200
    assert body["total"] >= 374 and body["invalid"] == 0
    assert body["accuracy"] > 0.8


def test_batch_rejects_bad_csv(client):
    r = client.post("/api/predict/batch", files={"file": ("x.csv", b"a,b\n1,2\n", "text/csv")})
    assert r.status_code == 400


def test_diary_crud(client):
    r = client.post("/api/diary", json={"entry_date": "2026-11-10", "note": "exam week", "person": RISKY})
    assert r.status_code == 201
    entry = r.json()
    assert entry["prediction"] in ("Insomnia", "Sleep Apnea")
    assert any(e["id"] == entry["id"] for e in client.get("/api/diary").json())
    assert client.delete(f"/api/diary/{entry['id']}").status_code == 204
    assert client.delete(f"/api/diary/{entry['id']}").status_code == 404


def test_insights_and_model(client):
    ins = client.get("/api/insights").json()
    assert sum(ins["class_counts"].values()) >= 374
    m = client.get("/api/model").json()
    assert len(m["comparison"]) == 7
    assert all(c["passed"] for c in m["sanity_checks"])


def test_ai_consultant_endpoint(client):
    # Test English consultation with zero-cost engine
    req_en = {"person": HEALTHY, "language": "en"}
    res_en = client.post("/api/ai-consultant", json=req_en)
    assert res_en.status_code == 200
    data_en = res_en.json()
    assert "consultation" in data_en and len(data_en["consultation"]) > 100
    assert "Actionable Routine" in data_en["consultation"]

    # Test Hindi consultation
    req_hi = {"person": RISKY, "language": "hi", "user_query": "Mujhe raat me neend nahi aati"}
    res_hi = client.post("/api/ai-consultant", json=req_hi)
    assert res_hi.status_code == 200
    data_hi = res_hi.json()
    assert "रूटीन" in data_hi["consultation"] or "नतीजा" in data_hi["consultation"]



def test_score_bounds():
    worst = {"Sleep Duration": 3, "Quality of Sleep": 1, "Stress Level": 10,
             "Physical Activity Level": 0, "Daily Steps": 0, "Heart Rate": 120}
    best = {"Sleep Duration": 8, "Quality of Sleep": 10, "Stress Level": 1,
            "Physical Activity Level": 90, "Daily Steps": 12000, "Heart Rate": 65}
    assert sleep_score(worst)["score"] == 0
    assert sleep_score(best)["score"] == 100


def test_frontend_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "SleepSense" in r.text
