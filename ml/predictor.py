"""Loads the trained model and turns one person's data into a full result:
prediction + probabilities + SHAP explanation.
"""
import json
from functools import cached_property

import joblib
import numpy as np
import pandas as pd
import shap

from ml.preprocess import (
    ARTIFACTS_DIR,
    BMI_CATEGORIES,
    CATEGORICAL_FEATURES,
    FEATURES,
    GENDERS,
)

CATEGORY_VALUES = {
    "Gender": GENDERS,
    "BMI Category": BMI_CATEGORIES,
}

# Friendly names + units used in the messages shown to the user
LABELS = {
    "Age": ("Age", " yrs"), "Sleep Duration": ("Sleep duration", " hrs"),
    "Quality of Sleep": ("Sleep quality", "/10"), "Physical Activity Level": ("Physical activity", " min"),
    "Stress Level": ("Stress level", "/10"), "Systolic BP": ("Systolic BP", " mmHg"),
    "Diastolic BP": ("Diastolic BP", " mmHg"), "Heart Rate": ("Heart rate", " bpm"),
    "Daily Steps": ("Daily steps", ""),
}


class ModelNotTrainedError(RuntimeError):
    pass


class Predictor:
    def __init__(self, artifacts_dir=ARTIFACTS_DIR):
        model_path = artifacts_dir / "model.joblib"
        if not model_path.exists():
            raise ModelNotTrainedError("Model not found. Run `python -m ml.train` first.")
        self.model = joblib.load(model_path)
        self.metrics = json.loads((artifacts_dir / "metrics.json").read_text())
        self.background = pd.read_csv(artifacts_dir / "background.csv")
        self.classes = list(self.model.classes_)

    # ---------- keeping inputs inside the training range ----------
    # The model only ever saw sleep 5.8-8.5 h, stress 3-8, etc. Outside that range it
    # would be extrapolating (e.g. "4 h of sleep is fine"), which is
    # not supported by any data. So every number is clipped to the nearest value
    # the model has seen, and the user is told about it.
    def clip(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X[FEATURES].copy()
        for col, (lo, hi) in self._ranges.items():
            X[col] = X[col].astype(float).clip(lo, hi)
        return X

    def adjustments(self, X: pd.DataFrame) -> list[dict]:
        """Which values of the first row were outside the training range."""
        row = X.iloc[0]
        out = []
        for col, (lo, hi) in self._ranges.items():
            v = float(row[col])
            if v < lo or v > hi:
                out.append({"feature": col, "value": v, "used": lo if v < lo else hi, "min": lo, "max": hi})
        return out

    @cached_property
    def n_neighbors(self):
        """For KNN: how many similar people vote on each prediction."""
        return getattr(self.model.steps[-1][1], "n_neighbors", None)

    # ---------- prediction ----------
    def predict(self, X: pd.DataFrame) -> list[dict]:
        proba = self.model.predict_proba(self.clip(X))
        results = []
        for row in proba:
            i = int(np.argmax(row))
            result = {
                "prediction": self.classes[i],
                "confidence": round(float(row[i]), 4),
                "probabilities": {c: round(float(p), 4) for c, p in zip(self.classes, row)},
            }
            if self.n_neighbors:
                result["neighbors"] = {"total": self.n_neighbors, "agree": int(round(row[i] * self.n_neighbors))}
            results.append(result)
        return results

    # ---------- reliability (out-of-distribution check) ----------
    # An ML model is only trustworthy for inputs similar to its training data.
    @cached_property
    def _ranges(self) -> dict:
        num = self.background.drop(columns=list(CATEGORY_VALUES))
        return {c: (float(num[c].min()), float(num[c].max())) for c in num.columns}

    @cached_property
    def _distance_reference(self):
        """Scaled training rows + the 95th percentile of each row's distance to
        its nearest other training row ("how far apart similar people usually are")."""
        Z = self.model.named_steps["prep"].transform(self.background[FEATURES])
        Z = Z.toarray() if hasattr(Z, "toarray") else np.asarray(Z)
        d = np.linalg.norm(Z[:, None, :] - Z[None, :, :], axis=2)
        np.fill_diagonal(d, np.inf)
        return Z, float(np.percentile(d.min(axis=1), 95))

    def reliability(self, X: pd.DataFrame) -> dict:
        adjusted = self.adjustments(X)
        warnings = []
        for a in adjusted:
            name, unit = LABELS[a["feature"]]
            side = "below the lowest" if a["value"] < a["min"] else "above the highest"
            warnings.append(f"{name} {a['value']:g}{unit} is {side} value in the training data "
                            f"({a['min']:g} to {a['max']:g}{unit}), so the model used {a['used']:g}{unit} instead.")
        Z, threshold = self._distance_reference
        z = self.model.named_steps["prep"].transform(self.clip(X))
        z = z.toarray() if hasattr(z, "toarray") else np.asarray(z)
        nearest = float(np.linalg.norm(Z - z, axis=1).min())
        if not warnings and nearest > threshold * 1.5:
            warnings.append("This combination of values is unusual compared with the people in the training data.")
        return {"level": "low" if warnings else "normal", "warnings": warnings, "adjusted": adjusted,
                "nearest_distance": round(nearest, 3), "threshold": round(threshold * 1.5, 3)}

    # ---------- SHAP explanation ----------
    # SHAP needs purely numeric input, so text columns are converted to number
    # codes for SHAP and converted back to text before calling the model.
    def _encode(self, X: pd.DataFrame) -> np.ndarray:
        X = X[FEATURES].copy()
        for col, values in CATEGORY_VALUES.items():
            X[col] = X[col].map(lambda v, vals=values: vals.index(v) if v in vals else vals.index(vals[-1]))
        return X.astype(float).to_numpy()

    def _decode(self, arr: np.ndarray) -> pd.DataFrame:
        X = pd.DataFrame(arr, columns=FEATURES)
        for col, values in CATEGORY_VALUES.items():
            X[col] = [values[int(round(v))] for v in X[col]]
        return X

    @cached_property
    def _explainer(self):
        bg = self._encode(self.background.sample(min(50, len(self.background)), random_state=0))
        f = lambda arr: self.model.predict_proba(self._decode(arr))  # noqa: E731
        return shap.PermutationExplainer(f, shap.maskers.Independent(bg), seed=0)

    def explain(self, X: pd.DataFrame, target_class: str) -> dict:
        """SHAP values for one row: how much each feature pushed the probability
        of `target_class` up (+) or down (-) compared with an average person."""
        np.random.seed(0)  # same input -> same explanation every time
        Xc = self.clip(X.iloc[[0]])
        sv = self._explainer(self._encode(Xc), max_evals=10 * (2 * len(FEATURES) + 1), silent=True)
        k = self.classes.index(target_class)
        values = sv.values[0][:, k]
        base = float(sv.base_values[0][k])
        row, used = X.iloc[0], Xc.iloc[0]
        contributions = sorted(
            (
                {
                    "feature": f,
                    "value": row[f] if f in CATEGORICAL_FEATURES else float(row[f]),
                    # the value the model actually saw (differs only when clipped)
                    "model_value": used[f] if f in CATEGORICAL_FEATURES else float(used[f]),
                    "impact": round(float(v), 4),
                }
                for f, v in zip(FEATURES, values)
            ),
            key=lambda d: abs(d["impact"]),
            reverse=True,
        )
        return {"target_class": target_class, "base_value": round(base, 4), "contributions": contributions}
