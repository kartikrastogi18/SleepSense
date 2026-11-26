"""Train, compare, tune and save the SleepSense model.

Run from the project root:
    python -m ml.train

What it does:
 1. Load + clean the dataset.
 2. Group identical rows together. The dataset has many exact duplicates;
    if a copy of a row is in the training set and another copy is in the test
    set, the test score is inflated. Group-aware splitting prevents that leak.
 3. Hold out ~20% of the groups as an untouched test set.
 4. Compare 7 algorithms with 5-fold group cross-validation.
 5. Pick the best CV score among models that pass behaviour checks on
    typical healthy / insomnia / apnea profiles, then check whether SMOTE helps.
 6. Tune the best model's hyperparameters with GridSearchCV.
 7. Evaluate the tuned model on the test set (accuracy, F1, confusion matrix,
    per-class report, permutation feature importance).
 8. Refit on all data and save the model + metrics to artifacts/.
"""
import json
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier, VotingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, cross_validate
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from ml.preprocess import (
    ARTIFACTS_DIR,
    CATEGORICAL_FEATURES,
    CLASSES,
    FEATURES,
    NUMERIC_FEATURES,
    TARGET,
    load_clean,
)

RANDOM_STATE = 42


def make_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        [
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
            ("num", StandardScaler(), NUMERIC_FEATURES),
        ]
    )


MODELS = {
    "Logistic Regression": LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
    "KNN": KNeighborsClassifier(n_neighbors=5),
    "Decision Tree": DecisionTreeClassifier(random_state=RANDOM_STATE),
    "Random Forest": RandomForestClassifier(n_estimators=200, random_state=RANDOM_STATE),
    "SVM": CalibratedClassifierCV(SVC(random_state=RANDOM_STATE), ensemble=False),
    "Gradient Boosting": GradientBoostingClassifier(random_state=RANDOM_STATE),
    # Soft voting = average the probabilities of two very different models:
    # Logistic Regression reacts smoothly to habits (sleep, stress), while
    # Random Forest captures threshold rules (high BMI + high BP -> apnea).
    "Voting (LR + RF)": VotingClassifier(
        [("lr", LogisticRegression(max_iter=2000, random_state=RANDOM_STATE)),
         ("rf", RandomForestClassifier(n_estimators=300, random_state=RANDOM_STATE))],
        voting="soft",
    ),
}

PARAM_GRIDS = {
    "Logistic Regression": {"model__C": [0.01, 0.1, 1, 10]},
    "KNN": {"model__n_neighbors": [3, 5, 7, 11], "model__weights": ["uniform", "distance"]},
    "Decision Tree": {"model__max_depth": [3, 4, 6, None], "model__min_samples_leaf": [1, 3, 5]},
    "Random Forest": {
        "model__n_estimators": [100, 300],
        "model__max_depth": [4, 6, None],
        "model__min_samples_leaf": [1, 3],
    },
    "SVM": {"model__estimator__C": [0.1, 1, 10], "model__estimator__gamma": ["scale", 0.1]},
    "Gradient Boosting": {
        "model__n_estimators": [100, 200],
        "model__learning_rate": [0.05, 0.1],
        "model__max_depth": [2, 3],
    },
    "Voting (LR + RF)": {
        "model__lr__C": [0.3, 1, 3],
        "model__rf__min_samples_leaf": [1, 3],
    },
}


_BASE = {"Gender": "Male", "Age": 35, "BMI Category": "Normal", "Systolic BP": 120,
         "Diastolic BP": 80, "Heart Rate": 70}
# Hand-made profiles with an obvious expected answer. Accuracy alone does not show
# whether the model behaves sensibly, so these are checked after training.
SANITY_CASES = [
    {"name": "Healthy: 8h good sleep, low stress, active", "expected": "None",
     "profile": {**_BASE, "Sleep Duration": 8.0, "Quality of Sleep": 8, "Physical Activity Level": 60,
                 "Stress Level": 3, "Daily Steps": 8000}},
    {"name": "Healthy: 7.5h sleep, low activity", "expected": "None",
     "profile": {**_BASE, "Sleep Duration": 7.5, "Quality of Sleep": 8, "Physical Activity Level": 30,
                 "Stress Level": 4, "Daily Steps": 6000}},
    {"name": "Insomnia: short poor sleep, high stress", "expected": "Insomnia",
     "profile": {**_BASE, "Age": 44, "BMI Category": "Overweight", "Systolic BP": 130, "Diastolic BP": 85,
                 "Heart Rate": 75, "Sleep Duration": 5.9, "Quality of Sleep": 4,
                 "Physical Activity Level": 30, "Stress Level": 8, "Daily Steps": 4000}},
    {"name": "Sleep apnea: obese, high BP, older", "expected": "Sleep Apnea",
     "profile": {**_BASE, "Age": 52, "BMI Category": "Obese", "Systolic BP": 140, "Diastolic BP": 95,
                 "Heart Rate": 80, "Sleep Duration": 6.1, "Quality of Sleep": 6,
                 "Physical Activity Level": 75, "Stress Level": 7, "Daily Steps": 7500}},
    {"name": "Overweight but good sleep habits: not insomnia", "expected": "not Insomnia",
     "profile": {**_BASE, "Age": 44, "BMI Category": "Overweight", "Systolic BP": 130, "Diastolic BP": 85,
                 "Sleep Duration": 7.8, "Quality of Sleep": 8, "Physical Activity Level": 45,
                 "Stress Level": 3, "Daily Steps": 8000}},
    {"name": "Obese, high BP, 8h sleep: not insomnia", "expected": "not Insomnia",
     "profile": {**_BASE, "Age": 50, "BMI Category": "Obese", "Systolic BP": 145, "Diastolic BP": 95,
                 "Heart Rate": 80, "Sleep Duration": 8.0, "Quality of Sleep": 7,
                 "Physical Activity Level": 40, "Stress Level": 5, "Daily Steps": 5000}},
]


def build_pipeline(model, use_smote: bool = False) -> Pipeline:
    steps = [("prep", make_preprocessor())]
    if use_smote:
        steps.append(("smote", SMOTE(random_state=RANDOM_STATE)))
    steps.append(("model", clone(model)))
    return Pipeline(steps)


def sanity_results(pipe) -> list[dict]:
    X = pd.DataFrame([c["profile"] for c in SANITY_CASES])[FEATURES]
    preds = pipe.predict(X)
    def ok(expected, pred):
        return pred != expected[4:] if expected.startswith("not ") else pred == expected
    return [{"name": c["name"], "expected": c["expected"], "predicted": p,
             "passed": bool(ok(c["expected"], p))} for c, p in zip(SANITY_CASES, preds)]


def passes_sanity(template, X, y) -> bool:
    """Checks the version that would be deployed: the same pipeline refit on all data."""
    return all(r["passed"] for r in sanity_results(clone(template).fit(X, y)))


def duplicate_groups(X: pd.DataFrame) -> np.ndarray:
    """Identical feature rows get the same group id."""
    return X.astype(str).agg("|".join, axis=1).factorize()[0]


def evaluate(pipe, X_test, y_test) -> dict:
    pred = pipe.predict(X_test)
    report = classification_report(y_test, pred, labels=CLASSES, output_dict=True, zero_division=0)
    return {
        "accuracy": round(accuracy_score(y_test, pred), 4),
        "f1_macro": round(f1_score(y_test, pred, average="macro"), 4),
        "confusion_matrix": confusion_matrix(y_test, pred, labels=CLASSES).tolist(),
        "report": {
            c: {k: round(v, 4) for k, v in report[c].items()} for c in CLASSES
        },
    }


def main() -> None:
    t0 = time.time()
    ARTIFACTS_DIR.mkdir(exist_ok=True)

    df = load_clean()
    X, y = df[FEATURES], df[TARGET]
    groups = duplicate_groups(X)
    print(f"Rows: {len(df)} | unique rows: {groups.max() + 1} | classes: {y.value_counts().to_dict()}")

    # ---- 1. Group-aware train/test split (~20% test) ----
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    train_idx, test_idx = next(outer.split(X, y, groups))
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    g_train = groups[train_idx]
    print(f"Train: {len(X_train)} rows | Test: {len(X_test)} rows (no duplicate shared)")

    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    # ---- 2. Compare all algorithms ----
    comparison = []
    for name, model in MODELS.items():
        pipe = build_pipeline(model, use_smote=False)
        scores = cross_validate(pipe, X_train, y_train, groups=g_train, cv=cv,
                                scoring=["accuracy", "f1_macro"])
        pipe.fit(X_train, y_train)
        test = evaluate(pipe, X_test, y_test)
        row = {
            "model": name,
            "cv_accuracy": round(scores["test_accuracy"].mean(), 4),
            "cv_accuracy_std": round(scores["test_accuracy"].std(), 4),
            "cv_f1_macro": round(scores["test_f1_macro"].mean(), 4),
            "test_accuracy": test["accuracy"],
            "test_f1_macro": test["f1_macro"],
            "sanity_passed": sum(r["passed"] for r in sanity_results(clone(pipe).fit(X, y))),
            "sanity_total": len(SANITY_CASES),
        }
        comparison.append(row)
        print(f"  {name:20s} CV acc {row['cv_accuracy']:.3f} | CV F1 {row['cv_f1_macro']:.3f} "
              f"| test acc {row['test_accuracy']:.3f} | sanity {row['sanity_passed']}/{row['sanity_total']}")

    # Pick the winner: best cross-validation F1 among models that pass every
    # behaviour check (the test set is never used for choosing).
    ranked = sorted(comparison, key=lambda r: r["cv_f1_macro"], reverse=True)
    sane = [r for r in ranked if r["sanity_passed"] == r["sanity_total"]]
    best_name = (sane or ranked)[0]["model"]
    print(f"Selected: {best_name}")

    # ---- 3. Does SMOTE help? (kept only if it improves CV F1 and passes the checks) ----
    smote_effect = {}
    for use_smote in (False, True):
        s = cross_validate(build_pipeline(MODELS[best_name], use_smote), X_train, y_train,
                           groups=g_train, cv=cv, scoring="f1_macro")
        smote_effect["with_smote" if use_smote else "without_smote"] = round(s["test_score"].mean(), 4)
    use_smote = (smote_effect["with_smote"] >= smote_effect["without_smote"]
                 and passes_sanity(build_pipeline(MODELS[best_name], True), X, y))
    print(f"SMOTE effect: {smote_effect} -> use SMOTE: {use_smote}")

    # ---- 4. Hyperparameter tuning ----
    base_pipe = build_pipeline(MODELS[best_name], use_smote)
    search = GridSearchCV(base_pipe, PARAM_GRIDS[best_name], cv=cv, scoring="f1_macro", n_jobs=-1)
    search.fit(X_train, y_train, groups=g_train)
    # "Before" = default hyperparameters with the same SMOTE choice
    default_fit = clone(base_pipe).fit(X_train, y_train)
    before = {
        "cv_f1_macro": smote_effect["with_smote" if use_smote else "without_smote"],
        "test_accuracy": evaluate(default_fit, X_test, y_test)["accuracy"],
    }
    tuned = search.best_estimator_
    tuned_test = evaluate(tuned, X_test, y_test)
    tuning = {
        "model": best_name,
        "best_params": {k.replace("model__", "").replace("estimator__", ""): v for k, v in search.best_params_.items()},
        "cv_f1_before": before["cv_f1_macro"],
        "cv_f1_after": round(search.best_score_, 4),
        "test_accuracy_before": before["test_accuracy"],
        "test_accuracy_after": tuned_test["accuracy"],
    }
    print(f"Tuning: {tuning}")

    # Keep the tuned version only if it is better in CV and still passes the checks
    tuning["accepted"] = bool(search.best_score_ >= before["cv_f1_macro"] and passes_sanity(tuned, X, y))
    if tuning["accepted"]:
        final_template, final_test = tuned, tuned_test
    else:
        final_template = default_fit
        final_test = evaluate(final_template, X_test, y_test)

    # ---- 5. Feature importance (permutation importance on the test set) ----
    perm = permutation_importance(final_template, X_test, y_test, scoring="f1_macro",
                                  n_repeats=20, random_state=RANDOM_STATE)
    importance = sorted(
        ({"feature": f, "importance": round(float(m), 4)}
         for f, m in zip(FEATURES, perm.importances_mean)),
        key=lambda d: d["importance"], reverse=True,
    )

    # ---- 6. Refit on ALL data for deployment and save ----
    final_model = clone(final_template).fit(X, y)
    joblib.dump(final_model, ARTIFACTS_DIR / "model.joblib")

    # Background sample used by the SHAP explainer and distance reference
    bg_sample = X.drop_duplicates()
    if len(bg_sample) > 200:
        bg_sample = bg_sample.sample(200, random_state=RANDOM_STATE)
    bg_sample.to_csv(ARTIFACTS_DIR / "background.csv", index=False)

    # ---- 7. Behaviour (sanity) checks on typical profiles ----
    sanity = sanity_results(final_model)
    for r in sanity:
        print(f"  sanity: {r['name']:45s} expected {r['expected']:12s} got {r['predicted']}")

    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "best_model": best_name,
        "classes": CLASSES,
        "dataset": {
            "rows": int(len(df)),
            "unique_rows": int(groups.max() + 1),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "class_counts": {k: int(v) for k, v in y.value_counts().items()},
        },
        "comparison": comparison,
        "smote": {**smote_effect, "used": bool(use_smote)},
        "tuning": tuning,
        "test": final_test,
        "feature_importance": importance,
        "sanity_checks": sanity,
        "training_seconds": round(time.time() - t0, 1),
    }
    (ARTIFACTS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(f"Final test accuracy {final_test['accuracy']:.3f}, F1 {final_test['f1_macro']:.3f}")
    print(f"Saved model + metrics to {ARTIFACTS_DIR} in {metrics['training_seconds']}s")


if __name__ == "__main__":
    main()
