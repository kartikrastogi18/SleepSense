"""Extra experiments for the project report. Run from the project root:

    python -m ml.experiments

1. Data leakage: a normal random K-fold split vs the group-aware split used
   in training. The dataset contains many exact duplicate rows, so a random
   split puts copies of the same person in both train and test folds.
2. Feature ablation: does adding Age and/or Occupation change accuracy?
3. Speed: how long one prediction, one SHAP explanation and one full API call take.
4. SHAP check: base value + sum of SHAP values must equal the predicted probability.

Results are written to artifacts/experiments.json.
"""
import json
import time
import warnings

import numpy as np
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.predictor import Predictor
from ml.preprocess import (ARTIFACTS_DIR, CATEGORICAL_FEATURES, FEATURES, NUMERIC_FEATURES, TARGET,
                           clean_dataframe, load_raw)
from ml.train import MODELS, RANDOM_STATE, build_pipeline, duplicate_groups

warnings.filterwarnings("ignore")
SCORING = ["accuracy", "f1_macro"]


def summary(res: dict) -> dict:
    return {
        "accuracy": round(float(res["test_accuracy"].mean()), 4),
        "accuracy_std": round(float(res["test_accuracy"].std()), 4),
        "f1_macro": round(float(res["test_f1_macro"].mean()), 4),
    }


def leakage_experiment(X, y, groups) -> list[dict]:
    rows = []
    random_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    group_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    for name in ["Logistic Regression", "KNN", "Random Forest", "Gradient Boosting", "Voting (LR + RF)"]:
        pipe = build_pipeline(clone(MODELS[name]))
        rnd = summary(cross_validate(pipe, X, y, cv=random_cv, scoring=SCORING))
        grp = summary(cross_validate(pipe, X, y, cv=group_cv, groups=groups, scoring=SCORING))
        rows.append({"model": name, "random_split": rnd, "group_split": grp,
                     "inflation_points": round((rnd["accuracy"] - grp["accuracy"]) * 100, 1)})
        print(f"  {name:20s} random {rnd['accuracy']:.3f} | group {grp['accuracy']:.3f}")
    return rows


def ablation_experiment(df, y, groups) -> list[dict]:
    variants = {
        "Final features (no Age, no Occupation)": ([], []),
        "+ Age": (["Age"], []),
        "+ Occupation": ([], ["Occupation"]),
        "+ Age + Occupation": (["Age"], ["Occupation"]),
    }
    # The groups come from the final feature set, which merges the most rows, so
    # duplicates stay in one fold for every variant (no leakage in any of them).
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    rows = []
    for label, (extra_num, extra_cat) in variants.items():
        cat, num = CATEGORICAL_FEATURES + extra_cat, NUMERIC_FEATURES + extra_num
        result = {"variant": label}
        for name in ["KNN", "Random Forest", "Voting (LR + RF)"]:
            pipe = Pipeline([
                ("prep", ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), cat),
                                            ("num", StandardScaler(), num)])),
                ("model", clone(MODELS[name])),
            ])
            result[name] = summary(cross_validate(pipe, df[cat + num], y, cv=cv, groups=groups, scoring=SCORING))
        rows.append(result)
        print(f"  {label:40s} " + " | ".join(f"{m} {result[m]['accuracy']:.3f}" for m in ["KNN", "Random Forest", "Voting (LR + RF)"]))
    return rows


def speed_and_shap(df) -> dict:
    from fastapi.testclient import TestClient
    from backend.app.main import app

    predictor = Predictor()
    one = df[FEATURES].iloc[[0]]
    t = time.perf_counter()
    for _ in range(200):
        predictor.predict(one)
    predict_ms = (time.perf_counter() - t) / 200 * 1000

    predictor.explain(one, "None")  # first call builds the explainer
    t = time.perf_counter()
    for _ in range(10):
        predictor.explain(one, "None")
    explain_ms = (time.perf_counter() - t) / 10 * 1000

    # SHAP additivity on 30 different people
    unique = df[FEATURES].drop_duplicates().sample(30, random_state=RANDOM_STATE)
    errors = []
    for i in range(len(unique)):
        row = unique.iloc[[i]]
        pred = predictor.predict(row)[0]
        exp = predictor.explain(row, pred["prediction"])
        total = exp["base_value"] + sum(c["impact"] for c in exp["contributions"])
        errors.append(abs(total - pred["probabilities"][pred["prediction"]]))

    person = {"gender": "Male", "age": 21, "sleep_duration": 6.2, "sleep_quality": 6, "activity": 60, "stress": 5,
              "bmi": "Normal", "systolic": 120, "diastolic": 80, "heart_rate": 70, "daily_steps": 6000}
    with TestClient(app) as client:
        client.post("/api/predict", json=person)  # warm-up
        t = time.perf_counter()
        for _ in range(10):
            client.post("/api/predict", json=person)
        api_ms = (time.perf_counter() - t) / 10 * 1000
        t = time.perf_counter()
        for _ in range(10):
            client.post("/api/screening", json={"snoring": True, "tired": True, "male": True})
        screening_ms = (time.perf_counter() - t) / 10 * 1000

    out = {"predict_ms": round(predict_ms, 2), "explain_ms": round(explain_ms, 1),
           "api_predict_with_shap_ms": round(api_ms, 1), "api_screening_ms": round(screening_ms, 2),
           "shap_additivity_max_error": round(float(max(errors)), 5), "shap_rows_checked": len(errors)}
    print("  ", out)
    return out


def main():
    raw = load_raw()
    df = clean_dataframe(raw)
    df["Occupation"] = raw.loc[df.index, "Occupation"]
    X, y = df[FEATURES], df[TARGET]
    groups = duplicate_groups(X)
    print(f"Rows {len(df)}, unique profiles {groups.max() + 1}")
    print("1. Leakage: random vs group-aware 5-fold CV")
    leakage = leakage_experiment(X, y, groups)
    print("2. Feature ablation (group-aware 5-fold CV)")
    ablation = ablation_experiment(df, y, groups)
    print("3./4. Speed and SHAP additivity")
    speed = speed_and_shap(df)
    result = {"rows": len(df), "unique_profiles": int(groups.max() + 1),
              "leakage": leakage, "ablation": ablation, "speed": speed}
    (ARTIFACTS_DIR / "experiments.json").write_text(json.dumps(result, indent=2))
    print(f"Saved {ARTIFACTS_DIR / 'experiments.json'}")


if __name__ == "__main__":
    main()
