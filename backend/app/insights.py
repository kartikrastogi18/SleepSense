"""Exploratory data analysis numbers for the Insights page."""
import pandas as pd

from ml.preprocess import CLASSES, NUMERIC_COLUMNS, TARGET, load_clean, load_raw


def _crosstab(df: pd.DataFrame, col: str, order=None) -> dict:
    ct = pd.crosstab(df[col], df[TARGET]).reindex(columns=CLASSES, fill_value=0)
    if order is not None:
        ct = ct.reindex([o for o in order if o in ct.index])
    return {
        "labels": [str(i) for i in ct.index],
        "series": {c: [int(v) for v in ct[c]] for c in CLASSES},
    }


def compute_insights() -> dict:
    raw = load_raw()
    df = load_clean()

    sleep_bins = pd.cut(df["Sleep Duration"], bins=[5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5],
                        labels=["5.5-6", "6-6.5", "6.5-7", "7-7.5", "7.5-8", "8-8.5"],
                        include_lowest=True)
    df_bins = df.assign(**{"Sleep Hours": sleep_bins.astype(str)})

    averages = (
        df.groupby(TARGET)[NUMERIC_COLUMNS].mean().reindex(CLASSES).round(1)
    )

    corr = df[NUMERIC_COLUMNS].corr().round(2)

    return {
        "summary": {
            "rows": int(len(raw)),
            "columns": int(raw.shape[1]),
            "duplicate_rows": int(raw.drop(columns=["Person ID"]).duplicated().sum()),
            "missing_values": int(raw.drop(columns=[TARGET]).isna().sum().sum()),
            "avg_sleep": round(float(df["Sleep Duration"].mean()), 2),
            "avg_stress": round(float(df["Stress Level"].mean()), 2),
        },
        "class_counts": {c: int((df[TARGET] == c).sum()) for c in CLASSES},
        "averages": {
            "features": NUMERIC_COLUMNS,
            "rows": {c: [float(v) for v in averages.loc[c]] for c in CLASSES},
        },
        "by_stress": _crosstab(df, "Stress Level", order=sorted(df["Stress Level"].unique())),
        "by_bmi": _crosstab(df, "BMI Category", order=["Normal", "Overweight", "Obese"]),
        "by_sleep_hours": _crosstab(df_bins, "Sleep Hours",
                                    order=["5.5-6", "6-6.5", "6.5-7", "7-7.5", "7.5-8", "8-8.5"]),
        "by_gender": _crosstab(df, "Gender"),
        # Occupation is not a model feature (dataset bias) but is shown for analysis
        "by_occupation": _crosstab(raw, "Occupation",
                                   order=raw["Occupation"].value_counts().index.tolist()),
        "correlation": {
            "features": NUMERIC_COLUMNS,
            "matrix": corr.values.tolist(),
        },
    }
