"""Save charts as PNG images for the project report / presentation.

Run after training:
    python -m ml.figures
Images are written to reports/figures/.
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ml.preprocess import ARTIFACTS_DIR, CLASSES, NUMERIC_COLUMNS, ROOT, TARGET, load_clean, load_raw  # noqa: E402

OUT = ROOT / "reports" / "figures"
COLORS = {"None": "#22c55e", "Insomnia": "#f59e0b", "Sleep Apnea": "#ef4444"}
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.3, "font.size": 10})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
    print("saved", OUT / name)


def stacked_pct(ax, df, col, order=None):
    ct = pd.crosstab(df[col], df[TARGET], normalize="index").reindex(columns=CLASSES, fill_value=0) * 100
    if order:
        ct = ct.reindex(order)
    bottom = np.zeros(len(ct))
    for c in CLASSES:
        ax.bar(ct.index.astype(str), ct[c], bottom=bottom, color=COLORS[c], label=c)
        bottom += ct[c].values
    ax.set_ylabel("% of people")
    ax.legend(fontsize=8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df, raw = load_clean(), load_raw()
    m = json.loads((ARTIFACTS_DIR / "metrics.json").read_text())

    fig, ax = plt.subplots(figsize=(5, 4))
    counts = df[TARGET].value_counts().reindex(CLASSES)
    ax.bar(counts.index, counts.values, color=[COLORS[c] for c in CLASSES])
    for i, v in enumerate(counts.values):
        ax.text(i, v + 3, str(v), ha="center")
    ax.set_title("Sleep disorder distribution")
    ax.set_ylabel("People")
    save(fig, "01_class_distribution.png")

    fig, ax = plt.subplots(figsize=(6, 4))
    stacked_pct(ax, df, "Stress Level")
    ax.set_title("Stress level vs sleep disorder")
    ax.set_xlabel("Stress level (1-10)")
    save(fig, "02_stress_vs_disorder.png")

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.boxplot([df.loc[df[TARGET] == c, "Sleep Duration"] for c in CLASSES], tick_labels=CLASSES)
    ax.set_title("Sleep duration by disorder")
    ax.set_ylabel("Hours")
    save(fig, "03_sleep_duration_boxplot.png")

    fig, ax = plt.subplots(figsize=(5, 4))
    stacked_pct(ax, df, "BMI Category", order=["Normal", "Overweight", "Obese"])
    ax.set_title("BMI category vs sleep disorder")
    save(fig, "04_bmi_vs_disorder.png")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    stacked_pct(ax, raw.fillna({TARGET: "None"}), "Occupation",
                order=raw["Occupation"].value_counts().index.tolist())
    ax.set_title("Occupation vs sleep disorder (why Occupation was dropped: it nearly decides the label)")
    ax.tick_params(axis="x", rotation=40)
    save(fig, "05_occupation_vs_disorder.png")

    fig, ax = plt.subplots(figsize=(7, 6))
    corr = df[NUMERIC_COLUMNS].corr()
    im = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=45, ha="right")
    ax.set_yticks(range(len(corr)), corr.columns)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7)
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Correlation heatmap")
    save(fig, "06_correlation_heatmap.png")

    comp = pd.DataFrame(m["comparison"])
    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = np.arange(len(comp))
    for k, (col, label) in enumerate([("cv_accuracy", "CV accuracy"), ("cv_f1_macro", "CV F1 (macro)"),
                                      ("test_accuracy", "Test accuracy")]):
        ax.bar(x + (k - 1) * 0.27, comp[col] * 100, width=0.27, label=label)
    ax.set_xticks(x, comp["model"], rotation=20)
    ax.set_ylim(50, 100)
    ax.set_ylabel("%")
    ax.set_title(f"Algorithm comparison (selected: {m['best_model']})")
    ax.legend()
    save(fig, "07_model_comparison.png")

    fig, ax = plt.subplots(figsize=(5, 4.5))
    cm = np.array(m["test"]["confusion_matrix"])
    ax.imshow(cm, cmap="Greens")
    ax.set_xticks(range(3), CLASSES)
    ax.set_yticks(range(3), CLASSES)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=13,
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.grid(False)
    ax.set_title(f"Confusion matrix (test accuracy {m['test']['accuracy'] * 100:.1f}%)")
    save(fig, "08_confusion_matrix.png")

    imp = pd.DataFrame(m["feature_importance"]).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.barh(imp["feature"], imp["importance"], color="#6d5ce7")
    ax.set_xlabel("Drop in F1 when feature is shuffled")
    ax.set_title("Permutation feature importance")
    save(fig, "09_feature_importance.png")


if __name__ == "__main__":
    main()
