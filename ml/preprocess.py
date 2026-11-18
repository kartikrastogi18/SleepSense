"""Loading and cleaning the Sleep Health and Lifestyle dataset.

Every part of the project (training, the API, batch upload) goes through
`clean_dataframe`, so the model always sees data in exactly the same shape.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "Sleep_health_and_lifestyle_dataset.csv"
ARTIFACTS_DIR = ROOT / "artifacts"

TARGET = "Sleep Disorder"
CLASSES = ["None", "Insomnia", "Sleep Apnea"]

# Occupation is NOT used as a feature: in this synthetic dataset it almost decides
# the label on its own (e.g. most Nurses have apnea), which does not generalise to
# real users such as students. It is still shown in the Data Insights page.
CATEGORICAL_FEATURES = ["Gender", "BMI Category"]
# All numeric columns, used for the charts / EDA.
NUMERIC_COLUMNS = [
    "Age",
    "Sleep Duration",
    "Quality of Sleep",
    "Physical Activity Level",
    "Stress Level",
    "Systolic BP",
    "Diastolic BP",
    "Heart Rate",
    "Daily Steps",
]
# Age is NOT used as a model feature either: the dataset only has adults aged 27-59,
# so the model could not say anything about 18-26 year olds (e.g. students), and
# removing Age did not lower the cross-validated accuracy. Without it, the
# prediction is equally valid for every adult age (18+).
NUMERIC_FEATURES = [c for c in NUMERIC_COLUMNS if c != "Age"]
FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES

GENDERS = ["Male", "Female"]
BMI_CATEGORIES = ["Normal", "Overweight", "Obese"]


def load_raw(path: Path = DATA_PATH) -> pd.DataFrame:
    # pandas treats the text "None" as missing by default, but in this dataset
    # "None" is a real class (no sleep disorder), so turn the NaNs back into "None".
    df = pd.read_csv(path)
    if TARGET in df.columns:
        df[TARGET] = df[TARGET].fillna("None")
    return df


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy with the model's feature columns (+ target if present)."""
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]

    # "126/83" -> Systolic 126, Diastolic 83
    if "Blood Pressure" in df.columns and "Systolic BP" not in df.columns:
        bp = df["Blood Pressure"].astype(str).str.split("/", expand=True)
        df["Systolic BP"] = pd.to_numeric(bp[0], errors="coerce")
        df["Diastolic BP"] = pd.to_numeric(bp[1], errors="coerce")

    # "Normal Weight" and "Normal" mean the same thing
    if "BMI Category" in df.columns:
        df["BMI Category"] = df["BMI Category"].replace({"Normal Weight": "Normal"})

    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    missing = [c for c in FEATURES if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    # Age is optional (only used for the charts), the target only exists in labelled data
    keep = FEATURES + [c for c in ("Age", TARGET) if c in df.columns]
    df = df[keep]
    if TARGET in df.columns:
        df[TARGET] = df[TARGET].fillna("None")
    return df


def load_clean(path: Path = DATA_PATH) -> pd.DataFrame:
    return clean_dataframe(load_raw(path))
